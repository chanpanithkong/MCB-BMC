"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { apiFetch, clearTokens, getAccessToken, setTokens } from "@/lib/api";
import { type Direction, LANGUAGES, type Lang, setCurrentLang, setPack, setZone, translate, tStatus } from "@/lib/i18n";
import { RESOURCES } from "@/lib/resources";

export interface UserProfile {
  id: string;
  username: string;
  email: string | null;
  full_name_en: string;
  full_name_km?: string | null;
  phone: string | null;
  division: string | null;
  position: string | null;
  preferred_lang: Lang;
  mfa_enabled: boolean;
  is_installation_admin: boolean;
  roles: { code: string; title: string; title_km?: string | null }[];
  tenant: { id: string; office_code: string; office_name: string; read_only: boolean };
  time_zone: string;
  today: string;
  licence_year: number | string | null;
  assurance: number;
  /** Letters per module: V view, C create, U edit, M controlled operation, A authorize. M does not include the others. */
  permissions: Record<string, string>;
  resource_permissions: Record<string, string>;
}

/** What the server wants before the person is signed in. */
export type NextStep =
  | { need: "nothing" | "code" | "activation" }
  | { need: "password"; changeToken: string }
  | { need: "enrolment"; setupToken: string; secret: string; qr: string };

interface SignInAnswer {
  mfa_required?: boolean;
  password_change_required?: boolean;
  change_token?: string;
  mfa_setup_required?: boolean;
  setup_token?: string;
  secret?: string;
  qr_svg?: string;
  waiting_for_activation?: boolean;
  access_token?: string;
  refresh_token?: string;
  user?: UserProfile;
}

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  lang: Lang;
  languages: { code: string; name: string }[];
  setLang: (l: Lang) => void;
  tr: (text: string, vars?: Record<string, string | number | null | undefined>) => string;
  ts: (status: string) => string;
  /** Rights on a module or, more exactly, on one resource such as "case-policies". Takes a letter or a word. */
  can: (moduleOrPath: string, right?: string) => boolean;
  roleNames: string;
  login: (username: string, password: string, totpCode?: string) => Promise<NextStep>;
  /** The next step of a sign-in: a new password, the code of a new authenticator, or the answer of single sign-on. */
  signInStep: (path: string, body: unknown) => Promise<NextStep>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);
const LETTERS: Record<string, string> = { view: "V", create: "C", update: "U", manage: "M", approve: "A" };

/** Pages that work without an account. */
export function isPublicPage(pathname: string): boolean {
  return pathname === "/login" || pathname.startsWith("/login/") || pathname === "/reset-password" || pathname === "/collect";
}

function languageName(tag: string): string {
  try {
    return new Intl.DisplayNames([tag], { type: "language" }).of(tag) || tag;
  } catch {
    return tag;
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  // Starts in English like the page from the server; reading the saved language here would make the two differ.
  const [lang, setLangState] = useState<Lang>("en");
  const [languages, setLanguages] = useState(LANGUAGES);
  const [packNo, setPackNo] = useState(0); // a loaded pack changes what tr() answers
  const pathname = usePathname();
  const router = useRouter();
  const signedIn = user !== null;

  const showUser = useCallback((me: UserProfile) => {
    setZone(me.time_zone);
    setUser(me);
    if (me.preferred_lang) setLangState(me.preferred_lang);
  }, []);

  const refreshProfile = useCallback(async () => {
    if (getAccessToken()) {
      try {
        showUser(await apiFetch<UserProfile>("/auth/me"));
      } catch {
        clearTokens();
        setUser(null);
      }
    }
    setLoading(false);
  }, [showUser]);

  useEffect(() => {
    try {
      const saved = localStorage.getItem("app.lang");
      if (saved) setLangState(saved);
    } catch {
      // ignore
    }
    refreshProfile();
  }, [refreshProfile]);

  // The published language packs of the authority: names for the menu and the texts of the chosen language (FR-131).
  useEffect(() => {
    setCurrentLang(lang);
    if (!signedIn) return;
    let current = true;
    apiFetch<{ languages: { tag: string }[]; direction?: Direction; texts?: Record<string, string> }>(`/locale-packs/interface?tag=${encodeURIComponent(lang)}`)
      .then((d) => {
        if (!current) return;
        setLanguages([...LANGUAGES, ...d.languages.filter((p) => !LANGUAGES.some((l) => l.code === p.tag)).map((p) => ({ code: p.tag, name: languageName(p.tag) }))]);
        setPack(d.texts ?? {});
        setCurrentLang(lang, d.direction ?? "ltr");
        setPackNo((n) => n + 1);
      })
      .catch(() => undefined);
    return () => {
      current = false;
    };
  }, [lang, signedIn]);

  useEffect(() => {
    if (!loading && !user && !isPublicPage(pathname)) router.replace("/login");
  }, [loading, user, pathname, router]);

  const setLang = async (l: Lang) => {
    setLangState(l);
    setCurrentLang(l);
    try {
      localStorage.setItem("app.lang", l);
    } catch {
      // ignore
    }
    if (user) await apiFetch("/auth/me/language", { method: "PATCH", body: JSON.stringify({ preferred_lang: l }) }).catch(() => undefined);
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const tr = useCallback((text: string, vars?: Record<string, string | number | null | undefined>) => translate(text, lang, vars), [lang, packNo]);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const ts = useCallback((status: string) => tStatus(status, lang), [lang, packNo]);

  const can = useCallback(
    (what: string, right = "V") => {
      const letters = (what in RESOURCES ? user?.resource_permissions[what] : user?.permissions[what]) ?? "";
      return letters.includes(LETTERS[right] ?? right);
    },
    [user]
  );

  const roleNames = useMemo(() => {
    if (!user) return "";
    const names = user.roles.map((r) => (lang === "km" && r.title_km) || r.title);
    return names.join(", ") || tr(user.is_installation_admin ? "Installation administrator" : "No role");
  }, [user, lang, tr]);

  const next = (res: SignInAnswer): NextStep => {
    if (res.mfa_required) return { need: "code" };
    if (res.password_change_required) return { need: "password", changeToken: res.change_token ?? "" };
    if (res.mfa_setup_required) return { need: "enrolment", setupToken: res.setup_token ?? "", secret: res.secret ?? "", qr: res.qr_svg ?? "" };
    if (res.waiting_for_activation) return { need: "activation" };
    if (res.access_token && res.user) {
      setTokens(res.access_token, res.refresh_token);
      showUser(res.user);
      setLoading(false);
      router.push("/");
    }
    return { need: "nothing" };
  };

  const signInStep = async (path: string, body: unknown) => next(await apiFetch<SignInAnswer>(path, { method: "POST", body: JSON.stringify(body) }));
  const login = (username: string, password: string, totpCode?: string) => signInStep("/auth/login", { username, password, ...(totpCode ? { totp_code: totpCode } : {}) });

  const logout = async () => {
    await apiFetch("/auth/logout", { method: "POST" }).catch(() => undefined);
    clearTokens();
    setUser(null);
    router.push("/login");
  };

  return (
    <AuthContext.Provider value={{ user, loading, lang, languages, setLang, tr, ts, can, roleNames, login, signInStep, logout, refreshProfile }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
