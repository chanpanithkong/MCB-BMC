"use client";

import React, { useCallback, useEffect, useState } from "react";
import { KeyRound, MonitorSmartphone, ShieldCheck, UserCheck } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { Badge, Button, Field, Input, Notice, PageHeader, Section, Select } from "@/components/ui";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/i18n";

interface MySession { id: string; device_ref: string; ip_address: string | null; current: boolean; last_seen_at: string }
interface SignIn { id: string; ip_address: string | null; success: boolean; failure_reason: string | null; created_at: string }
type Note = { tone: "success" | "danger"; text: string } | null;

function PasswordCard() {
  const { tr } = useAuth();
  const [now, setNow] = useState("");
  const [next, setNext] = useState("");
  const [again, setAgain] = useState("");
  const [note, setNote] = useState<Note>(null);
  const change = async (e: React.FormEvent) => {
    e.preventDefault();
    if (next !== again) return setNote({ tone: "danger", text: tr("The two passwords are not the same.") });
    try {
      await apiFetch("/auth/change-password", { method: "POST", body: JSON.stringify({ current_password: now, new_password: next }) });
      setNow(""); setNext(""); setAgain("");
      setNote({ tone: "success", text: tr("Password changed. Your other sessions have ended.") });
    } catch (err) {
      setNote({ tone: "danger", text: err instanceof Error ? err.message : String(err) });
    }
  };
  return (
    <Section title="Change Password">
      <form onSubmit={change} className="space-y-3">
        <Field label="Current password" htmlFor="pw-now"><Input id="pw-now" type="password" autoComplete="current-password" value={now} onChange={(e) => setNow(e.target.value)} required /></Field>
        <Field label="New password" htmlFor="pw-new" help="At least 8 characters with a capital letter, a small letter, a digit and a sign."><Input id="pw-new" type="password" autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} required /></Field>
        <Field label="New password again" htmlFor="pw-again"><Input id="pw-again" type="password" autoComplete="new-password" value={again} onChange={(e) => setAgain(e.target.value)} required /></Field>
        {note && <Notice tone={note.tone}>{note.text}</Notice>}
        <Button type="submit"><KeyRound className="size-4" /> {tr("Save")}</Button>
      </form>
    </Section>
  );
}

function AuthenticatorCard() {
  const { tr, user, refreshProfile } = useAuth();
  const [password, setPassword] = useState("");
  const [setup, setSetup] = useState<{ secret: string; qr_svg: string } | null>(null);
  const [code, setCode] = useState("");
  const [note, setNote] = useState<Note>(null);
  const run = async (e: React.FormEvent) => {
    e.preventDefault();
    setNote(null);
    try {
      if (user?.mfa_enabled) {
        await apiFetch("/auth/mfa/disable", { method: "POST", body: JSON.stringify({ password }) });
        setNote({ tone: "success", text: tr("The authenticator is disconnected.") });
      } else if (!setup) {
        setSetup(await apiFetch<{ secret: string; qr_svg: string }>("/auth/mfa/setup", { method: "POST", body: JSON.stringify({ password }) }));
        setPassword("");
        return;
      } else {
        await apiFetch("/auth/mfa/enable", { method: "POST", body: JSON.stringify({ code }) });
        setSetup(null);
        setNote({ tone: "success", text: tr("The authenticator is connected.") });
      }
      setPassword("");
      setCode("");
      await refreshProfile();
    } catch (err) {
      setNote({ tone: "danger", text: err instanceof Error ? err.message : String(err) });
    }
  };
  return (
    <Section title="Authenticator app" description="A second factor besides the password. Approvals and exports ask for its code." actions={<Badge tone={user?.mfa_enabled ? "emerald" : "slate"}>{user?.mfa_enabled ? "Connected" : "Not connected"}</Badge>}>
      <form onSubmit={run} className="space-y-3">
        {setup ? (
          <>
            <div className="w-44 rounded-xl border border-border bg-white p-3 [&_svg]:h-auto [&_svg]:w-full" dangerouslySetInnerHTML={{ __html: setup.qr_svg }} />
            <p className="text-xs text-muted-foreground khmer-safe">{tr("Cannot scan? Type this key into the app:")} <code className="break-all text-foreground select-all">{setup.secret}</code></p>
            <Field label="Authenticator Code (6 digits)" htmlFor="mfa-code"><Input id="mfa-code" inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={code} onChange={(e) => setCode(e.target.value)} required /></Field>
          </>
        ) : (
          <Field label="Current password" htmlFor="mfa-password"><Input id="mfa-password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required /></Field>
        )}
        {note && <Notice tone={note.tone}>{note.text}</Notice>}
        <Button type="submit" variant={user?.mfa_enabled ? "outline" : "primary"}><ShieldCheck className="size-4" /> {tr(user?.mfa_enabled ? "Disconnect" : setup ? "Confirm" : "Connect")}</Button>
      </form>
    </Section>
  );
}

export default function AccountPage() {
  const { user, tr, ts, lang, languages, setLang, roleNames } = useAuth();
  const [sessions, setSessions] = useState<MySession[]>([]);
  const [signIns, setSignIns] = useState<SignIn[]>([]);
  const [error, setError] = useState("");
  const load = useCallback(async () => {
    try {
      const [s, h] = await Promise.all([apiFetch<MySession[]>("/auth/sessions"), apiFetch<SignIn[]>("/auth/login-history")]);
      setSessions(s);
      setSignIns(h);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }, []);
  useEffect(() => { load(); }, [load]);
  if (!user) return null;

  const facts: [string, string | null][] = [["Login name", user.username], ["Roles", roleNames], ["Authority", `${user.tenant.office_code} · ${user.tenant.office_name}`], ["Division", user.division], ["Position", user.position], ["E-mail", user.email], ["Phone", user.phone]];
  return (
    <div className="space-y-5">
      <PageHeader title="My Account" subtitle={(lang === "km" && user.full_name_km) || user.full_name_en} icon={UserCheck} />
      {error && <Notice tone="danger">{error}</Notice>}
      <div className="grid grid-cols-1 items-start gap-4 lg:grid-cols-2">
        <Section title="About me" description="An administrator changes these entries.">
          <dl className="grid grid-cols-[auto_1fr] gap-x-5 gap-y-2 text-sm">
            {facts.map(([k, v]) => (
              <React.Fragment key={k}><dt className="text-muted-foreground khmer-safe">{tr(k)}</dt><dd className="break-words khmer-safe">{v || "—"}</dd></React.Fragment>
            ))}
          </dl>
          <Field label="Interface Language" className="mt-4">
            <Select aria-label={tr("Interface Language")} value={lang} onChange={(e) => setLang(e.target.value)}>
              {languages.map((l) => <option key={l.code} value={l.code}>{l.name}</option>)}
            </Select>
          </Field>
        </Section>
        <PasswordCard />
        <AuthenticatorCard />
        <Section title="Where I am signed in">
          <ul className="divide-y divide-border text-sm">
            {sessions.map((s) => (
              <li key={s.id} className="flex items-center justify-between gap-3 py-2.5">
                <span className="flex min-w-0 items-start gap-2.5">
                  <MonitorSmartphone className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
                  <span className="min-w-0"><span className="block truncate">{s.device_ref}</span><span className="block text-xs text-muted-foreground">{s.ip_address} · {formatDateTime(s.last_seen_at, lang)}</span></span>
                </span>
                {s.current ? <Badge tone="emerald">This device</Badge> : <Button size="sm" variant="outline" onClick={() => apiFetch(`/auth/sessions/${s.id}`, { method: "DELETE" }).then(load, (e) => setError(e.message))}>{tr("End")}</Button>}
              </li>
            ))}
          </ul>
        </Section>
      </div>
      <Section title="My last sign-ins" description="Tell an administrator when you do not recognise one.">
        <ul className="divide-y divide-border text-sm">
          {signIns.slice(0, 10).map((h) => (
            <li key={h.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <span className="flex items-center gap-2"><Badge tone={h.success ? "emerald" : "rose"}>{h.success ? "Signed in" : "Refused"}</Badge> <span className="text-xs text-muted-foreground khmer-safe">{h.failure_reason ? ts(h.failure_reason) : ""}</span></span>
              <span className="text-xs text-muted-foreground tabular-nums">{h.ip_address} · {formatDateTime(h.created_at, lang)}</span>
            </li>
          ))}
        </ul>
      </Section>
    </div>
  );
}
