"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { apiFetch, clearTokens, getAccessToken, setTokens } from "@/lib/api";
import { DICTIONARY, Lang, setCurrentLang, translate, tStatus } from "@/lib/i18n";

export interface BranchOption {
  id: string;
  code: string;
  name_en: string;
  name_km?: string;
}

export interface UserProfile {
  id: string;
  username: string;
  email: string;
  full_name_en: string;
  full_name_km?: string;
  phone: string;
  role_code: string;
  role_name_en: string;
  role_name_km?: string;
  branch_id?: string | null;
  preferred_lang: Lang;
  mfa_enabled?: boolean;
  permissions: Record<string, Record<string, boolean>>;
}

/** What the server wants before the person is signed in. */
export type NextStep = { need: "nothing" | "code" } | { need: "password"; changeToken: string };

interface SignInAnswer {
  mfa_required?: boolean;
  password_change_required?: boolean;
  change_token?: string;
  access_token?: string;
  refresh_token?: string;
  user?: UserProfile;
}

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  lang: Lang;
  setLang: (l: Lang) => void;
  exchangeRate: number;
  setExchangeRate: (r: number) => void;
  branches: BranchOption[];
  activeBranchId: string;
  setActiveBranchId: (id: string) => void;
  t: (typeof DICTIONARY)["en"] | (typeof DICTIONARY)["km"];
  tr: (text: string, vars?: Record<string, string | number | null | undefined>) => string;
  ts: (status: string) => string;
  can: (module: string, action?: string) => boolean;
  login: (username: string, password: string, totpCode?: string) => Promise<NextStep>;
  replaceTemporaryPassword: (changeToken: string, newPassword: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  // Starts in English like the page from the server; reading the saved language here would make the two differ.
  const [lang, setLangState] = useState<Lang>("en");
  const [exchangeRate, setExchangeRate] = useState<number>(4050);
  const [branches, setBranches] = useState<BranchOption[]>([]);
  const [activeBranchId, setActiveBranchIdState] = useState<string>(() => {
    if (typeof window !== "undefined") {
      return localStorage.getItem("app.branch") || "";
    }
    return "";
  });
  const pathname = usePathname();
  const router = useRouter();

  const setActiveBranchId = useCallback((id: string) => {
    setActiveBranchIdState(id);
    try {
      if (id) localStorage.setItem("app.branch", id);
      else localStorage.removeItem("app.branch");
    } catch {
      // ignore
    }
  }, []);

  const loadAuxContext = useCallback(async () => {
    try {
      const [settings, brList] = await Promise.all([
        apiFetch<{ exchange_rate_khr: number }>("/settings/public"),
        apiFetch<BranchOption[]>("/settings/branches").catch(() => []),
      ]);
      if (settings?.exchange_rate_khr) {
        setExchangeRate(settings.exchange_rate_khr);
      }
      if (Array.isArray(brList)) {
        setBranches(brList);
      }
    } catch {
      // ignore
    }
  }, []);

  const refreshProfile = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiFetch<UserProfile>("/auth/me");
      setUser(me);
      if (me.preferred_lang === "km" || me.preferred_lang === "en") {
        setLangState(me.preferred_lang);
      }
      await loadAuxContext();
    } catch {
      clearTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [loadAuxContext]);

  useEffect(() => {
    try {
      const saved = localStorage.getItem("app.lang");
      if (saved === "km" || saved === "en") setLangState(saved);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    setCurrentLang(lang);
  }, [lang]);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  useEffect(() => {
    const isPublic = pathname === "/login" || pathname === "/reset-password" || pathname.startsWith("/p/");
    if (!loading && !user && !isPublic) {
      router.replace("/login");
    }
  }, [loading, user, pathname, router]);

  const setLang = async (l: Lang) => {
    setLangState(l);
    setCurrentLang(l);
    try {
      localStorage.setItem("app.lang", l);
    } catch {
      // ignore
    }
    if (user) {
      try {
        await apiFetch("/auth/me/language", {
          method: "PATCH",
          body: JSON.stringify({ preferred_lang: l }),
        });
      } catch {
        // non-blocking
      }
    }
  };

  const tr = useCallback(
    (text: string, vars?: Record<string, string | number | null | undefined>) => translate(text, lang, vars),
    [lang]
  );

  const ts = useCallback((status: string) => tStatus(status, lang), [lang]);

  const can = useCallback(
    (module: string, action = "view"): boolean => {
      if (!user) return false;
      if (user.role_code === "SUPER_ADMIN") return true;
      const mod = user.permissions?.[module];
      if (!mod) return false;
      if (mod.can_manage) return true;
      const key = `can_${action}`;
      return Boolean(mod[key]);
    },
    [user]
  );

  const enter = async (res: SignInAnswer) => {
    if (!res.access_token || !res.refresh_token || !res.user) return;
    setTokens(res.access_token, res.refresh_token);
    setUser(res.user);
    if (res.user.preferred_lang === "km" || res.user.preferred_lang === "en") {
      setLangState(res.user.preferred_lang);
    }
    await loadAuxContext();
    router.push("/");
  };

  const login = async (username: string, password: string, totpCode?: string): Promise<NextStep> => {
    const res = await apiFetch<SignInAnswer>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password, ...(totpCode ? { totp_code: totpCode } : {}) }),
    });
    if (res.mfa_required) return { need: "code" };
    if (res.password_change_required && res.change_token) return { need: "password", changeToken: res.change_token };
    await enter(res);
    return { need: "nothing" };
  };

  const replaceTemporaryPassword = async (changeToken: string, newPassword: string) => {
    await enter(
      await apiFetch<SignInAnswer>("/auth/login/new-password", {
        method: "POST",
        body: JSON.stringify({ change_token: changeToken, new_password: newPassword }),
      })
    );
  };

  const logout = async () => {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {
      // ignore
    }
    clearTokens();
    setUser(null);
    router.push("/login");
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        lang,
        setLang,
        exchangeRate,
        setExchangeRate,
        branches,
        activeBranchId,
        setActiveBranchId,
        t: DICTIONARY[lang],
        tr,
        ts,
        can,
        login,
        replaceTemporaryPassword,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
