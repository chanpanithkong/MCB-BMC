"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Building2, Globe, KeyRound, Loader2, LockKeyhole, Scale, ScrollText, ShieldCheck } from "lucide-react";
import { LanguageMenu } from "@/components/language-menu";
import { type NextStep, useAuth } from "@/components/auth-provider";
import { Button, Input, Notice } from "@/components/ui";
import { apiFetch } from "@/lib/api";

/** Only a test system (ALLOW_DEMO_LOGINS=true) sends these; the list is SEED_USERS in backend app/services/seed.py. */
interface DemoAccount {
  username: string;
  password: string;
  role: string;
  name_en: string;
  name_km?: string;
}

const FEATURES = [
  { icon: Scale, title: "Rules with dates", text: "Every licence follows the policy version that was in force, and old cases keep theirs." },
  { icon: ShieldCheck, title: "Two people for every approval", text: "Nobody approves their own work. Approvals ask for a second factor." },
  { icon: ScrollText, title: "A record nobody can change", text: "Each step is chained to the one before, so a missing or altered entry is found." },
  { icon: Globe, title: "Khmer and English", text: "Every screen and message in both languages, with names in their own script." },
];

export default function LoginPage() {
  const { login, signInStep, tr, lang } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [step, setStep] = useState<NextStep>({ need: "nothing" });
  const [newPassword, setNewPassword] = useState("");
  const [repeated, setRepeated] = useState("");
  const [demo, setDemo] = useState<DemoAccount[]>([]);
  const [providers, setProviders] = useState<{ id: string; name: string; authority: string }[]>([]);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    apiFetch<DemoAccount[]>("/auth/demo-accounts").then(setDemo).catch(() => {});
    apiFetch<{ id: string; name: string; authority: string }[]>("/auth/sso/providers").then(setProviders).catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (step.need === "password") {
        if (newPassword !== repeated) setError(tr("The two passwords are not the same."));
        else setStep(await signInStep("/auth/login/new-password", { change_token: step.changeToken, new_password: newPassword }));
      } else if (step.need === "enrolment") {
        setStep(await signInStep("/auth/login/enrol", { setup_token: step.setupToken, code: totpCode }));
      } else {
        setStep(await login(username, password, step.need === "code" ? totpCode : undefined));
      }
      setTotpCode("");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : tr("Sign in failed"));
    } finally {
      setSubmitting(false);
    }
  };

  const single = async (id: string) => {
    setError("");
    try {
      window.location.href = (await apiFetch<{ url: string }>(`/auth/sso/${id}/start`, { method: "POST" })).url;
    } catch (err) {
      setError(err instanceof Error ? err.message : tr("Sign in failed"));
    }
  };

  const codeInput = (
    <div className="grid gap-1.5">
      <label htmlFor="code" className="text-sm font-medium khmer-safe">{tr("Authenticator Code (6 digits)")}</label>
      <Input id="code" autoFocus className="h-10 font-mono tracking-widest" inputMode="numeric" autoComplete="one-time-code" maxLength={6} placeholder="123456" value={totpCode} onChange={(e) => setTotpCode(e.target.value)} required />
    </div>
  );

  return (
    <div className="grid min-h-screen bg-background lg:grid-cols-[1.1fr_1fr]">
      <aside className="relative hidden overflow-hidden bg-[linear-gradient(150deg,oklch(0.3_0.06_175),oklch(0.22_0.045_195))] p-12 text-white lg:flex lg:flex-col">
        <div aria-hidden className="absolute -top-24 -left-24 size-96 rounded-full bg-[oklch(0.6_0.12_165)] opacity-25 blur-3xl" />
        <div aria-hidden className="absolute -right-20 bottom-0 size-80 rounded-full bg-[oklch(0.75_0.13_80)] opacity-20 blur-3xl" />
        <div aria-hidden className="absolute inset-0 bg-[radial-gradient(circle_at_1px_1px,rgb(255_255_255/0.06)_1px,transparent_0)] [background-size:22px_22px]" />

        <div className="relative flex items-center gap-3">
          <span className="relative grid size-10 place-items-center rounded-xl bg-white/12 ring-1 ring-white/20 backdrop-blur">
            <Building2 className="size-5" />
            <span className="absolute -right-0.5 -bottom-0.5 size-3 rounded-full border-2 border-[oklch(0.28_0.055_180)] bg-[oklch(0.78_0.13_80)]" />
          </span>
          <div>
            <p className="font-semibold tracking-tight">MBL</p>
            <p className="text-xs text-white/60 khmer-safe">{tr("Money Changer Business Licensing System")}</p>
          </div>
        </div>

        <div className="relative mt-auto max-w-lg">
          <h2 className="text-3xl leading-tight font-semibold tracking-tight khmer-safe">
            {tr("Every licence letter traceable to its holder, premises and decision.")}
          </h2>
          <ul className="mt-8 grid gap-5">
            {FEATURES.map((f) => (
              <li key={f.title} className="flex gap-3">
                <span className="grid size-9 shrink-0 place-items-center rounded-lg bg-white/10 ring-1 ring-white/15">
                  <f.icon className="size-4" />
                </span>
                <span>
                  <span className="block text-sm font-medium khmer-safe">{tr(f.title)}</span>
                  <span className="block text-sm text-white/65 khmer-safe">{tr(f.text)}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
      </aside>

      <main className="flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-sm">
          <div className="mb-6 flex justify-end gap-1 text-xs">
            <LanguageMenu />
          </div>

          <div className="mb-8 lg:hidden">
            <p className="text-lg font-semibold">MBL</p>
            <p className="text-sm text-muted-foreground khmer-safe">{tr("Money Changer Business Licensing System")}</p>
          </div>

          <h1 className="text-2xl font-semibold tracking-tight text-foreground khmer-safe">{tr("Welcome back")}</h1>
          <p className="mt-1 mb-7 text-sm text-muted-foreground khmer-safe">{tr("Sign in with your staff account to continue.")}</p>

          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="rounded-lg border border-danger/20 bg-danger-soft/70 px-3.5 py-2.5 text-sm text-danger">
                {error}
              </div>
            )}
            {step.need === "password" ? (
              <>
                <p className="rounded-lg bg-muted px-3.5 py-2.5 text-sm khmer-safe">
                  {tr("You signed in with a temporary password. Choose your own to go on: at least 8 characters with a capital letter, a small letter, a digit and a sign.")}
                </p>
                <div className="grid gap-1.5">
                  <label htmlFor="new-password" className="text-sm font-medium khmer-safe">{tr("New password")}</label>
                  <Input id="new-password" className="h-10" type="password" autoComplete="new-password" autoFocus value={newPassword} onChange={(e) => setNewPassword(e.target.value)} required />
                </div>
                <div className="grid gap-1.5">
                  <label htmlFor="repeat-password" className="text-sm font-medium khmer-safe">{tr("New password again")}</label>
                  <Input id="repeat-password" className="h-10" type="password" autoComplete="new-password" value={repeated} onChange={(e) => setRepeated(e.target.value)} required />
                </div>
              </>
            ) : step.need === "enrolment" ? (
              <>
                <Notice>{tr("Connect an authenticator app once: scan the picture with Google Authenticator, Microsoft Authenticator or another app, then type the code it shows.")}</Notice>
                {/* SVG made by our own server from the secret, no text of other people in it */}
                <div className="mx-auto w-48 rounded-xl border border-border bg-white p-3 [&_svg]:h-auto [&_svg]:w-full" dangerouslySetInnerHTML={{ __html: step.qr }} />
                <p className="text-xs text-muted-foreground khmer-safe">{tr("Cannot scan? Type this key into the app:")} <code className="break-all text-foreground select-all">{step.secret}</code></p>
                {codeInput}
              </>
            ) : step.need === "activation" ? (
              <Notice tone="success">{tr("Your authenticator is connected. An administrator now checks and activates your account; then you can sign in.")}</Notice>
            ) : (
              <>
                <div className="grid gap-1.5">
                  <label htmlFor="username" className="text-sm font-medium khmer-safe">{tr("Username")}</label>
                  <Input
                    id="username"
                    className="h-10"
                    autoComplete="username"
                    autoFocus
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    required
                  />
                </div>
                <div className="grid gap-1.5">
                  <div className="flex items-center justify-between">
                    <label htmlFor="password" className="text-sm font-medium khmer-safe">{tr("Password")}</label>
                    <Link href="/reset-password" className="text-xs font-medium text-primary hover:underline khmer-safe">
                      {tr("Forgot password?")}
                    </Link>
                  </div>
                  <Input
                    id="password"
                    className="h-10"
                    type="password"
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                  />
                </div>
                {step.need === "code" && codeInput}
              </>
            )}
            {step.need === "activation" ? (
              <Button type="button" variant="outline" className="h-10 w-full" onClick={() => setStep({ need: "nothing" })}>{tr("Back to Sign In")}</Button>
            ) : (
              <Button type="submit" className="h-10 w-full khmer-safe" disabled={submitting}>
                {submitting ? <Loader2 className="size-4 animate-spin" /> : <LockKeyhole className="size-4" />}
                {tr(step.need === "password" ? "Save and sign in" : step.need === "enrolment" ? "Connect" : "Sign in")}
              </Button>
            )}
          </form>

          {providers.length > 0 && step.need === "nothing" && (
            <div className="mt-4 space-y-2">
              {providers.map((p) => (
                <Button key={p.id} type="button" variant="outline" className="h-10 w-full" onClick={() => single(p.id)}>
                  <KeyRound className="size-4" /> <span className="truncate khmer-safe">{tr("Sign in with {name}", { name: `${p.name} · ${p.authority}` })}</span>
                </Button>
              ))}
            </div>
          )}

          {demo.length > 0 && step.need === "nothing" && (
            <div className="mt-6 border-t border-border pt-4">
              <p className="mb-2.5 text-xs font-semibold text-muted-foreground khmer-safe">{tr("Test system: choose a demo account")}</p>
              <div className="grid grid-cols-2 gap-1.5">
                {demo.map((acc) => (
                  <button
                    key={acc.username}
                    type="button"
                    onClick={() => {
                      setUsername(acc.username);
                      setPassword(acc.password);
                    }}
                    className={`cursor-pointer rounded-lg border px-2.5 py-1.5 text-left transition-colors ${
                      username === acc.username
                        ? "border-primary/40 bg-accent text-accent-foreground"
                        : "border-border bg-card text-foreground hover:bg-muted/50"
                    }`}
                  >
                    <div className="text-xs font-medium khmer-safe">{(lang === "km" && acc.name_km) || acc.name_en}</div>
                    <div className="text-[10.5px] text-muted-foreground">{acc.username}</div>
                  </button>
                ))}
              </div>
            </div>
          )}

          <p className="mt-6 border-t border-border pt-4 text-xs text-muted-foreground khmer-safe">
            {tr("Authorised staff only. Sign-in activity, failed attempts and lockouts are audited.")}
          </p>
        </div>
      </main>
    </div>
  );
}
