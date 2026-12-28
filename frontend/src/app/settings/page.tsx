"use client";

import React, { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { MessagingPanel } from "@/components/settings/messaging-panel";
import { apiFetch } from "@/lib/api";
import { Button, Card, cn, Input, PageHeader, Select } from "@/components/ui";

interface Settings {
  org_name_en: string;
  org_name_km: string;
  address: string;
  phone: string;
  email: string;
  logo_url: string | null;
  default_lang: string;
  timezone: string;
}

const FIELDS = ["org_name_en", "org_name_km", "logo_url", "address", "phone", "email", "default_lang", "timezone"] as const;

export default function SettingsPage() {
  const { tr, can } = useAuth();
  const [s, setS] = useState<Settings | null>(null);
  const [msg, setMsg] = useState("");
  const [tab, setTab] = useState<"general" | "messaging">("general");
  const editable = can("settings", "update");

  useEffect(() => {
    apiFetch<Settings>("/settings").then(setS).catch((e) => setMsg(e.message));
  }, []);

  if (!s) return <div className="text-sm text-muted-foreground">{msg || tr("Loading data...")}</div>;

  const field = (key: keyof Settings, label: string, type = "text") => (
    <label className="text-xs font-medium text-muted-foreground khmer-safe">
      {tr(label)}
      <Input
        type={type}
        disabled={!editable}
        value={String(s[key] ?? "")}
        onChange={(e) => setS({ ...s, [key]: e.target.value })}
      />
    </label>
  );

  const save = async () => {
    setMsg("");
    try {
      const body = Object.fromEntries(FIELDS.map((k) => [k, s[k] || (k === "logo_url" ? null : s[k])]));
      setS(await apiFetch<Settings>("/settings", { method: "PATCH", body: JSON.stringify(body) }));
      setMsg(tr("Settings saved"));
    } catch (e: unknown) {
      setMsg(e instanceof Error ? e.message : "Save failed");
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title={tr("Settings")}
        subtitle="Name and contacts of the authority, language and alerts"
        action={editable && tab === "general" && <Button variant="secondary" onClick={save}><Save className="h-4 w-4" /> {tr("Save")}</Button>}
      />
      {editable && (
        <div role="tablist" className="flex gap-1 border-b border-border">
          {([["general", "General"], ["messaging", "Messaging"]] as const).map(([id, label]) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={tab === id}
              onClick={() => setTab(id)}
              className={cn(
                "khmer-safe -mb-px cursor-pointer border-b-2 px-4 py-2 text-sm font-medium transition-colors",
                tab === id ? "border-primary text-foreground" : "border-transparent text-muted-foreground hover:text-foreground"
              )}
            >
              {tr(label)}
            </button>
          ))}
        </div>
      )}
      {tab === "messaging" ? <MessagingPanel /> : <>
      {msg && <Card className="p-3 text-sm">{msg}</Card>}
      <Card className="p-5">
        <h2 className="mb-3 text-sm font-semibold">{tr("Organisation Profile")}</h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {field("org_name_en", "Organisation Name (EN)")}
          {field("org_name_km", "Organisation Name (KM)")}
          {field("address", "Address")}
          {field("phone", "Phone")}
          {field("email", "E-mail", "email")}
          {field("logo_url", "Address of the logo (https)")}
        </div>
      </Card>
      <Card className="p-5">
        <h2 className="mb-3 text-sm font-semibold">{tr("Language and time")}</h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <label className="text-xs font-medium text-muted-foreground">
            {tr("Default Language")}
            <Select disabled={!editable} value={s.default_lang} onChange={(e) => setS({ ...s, default_lang: e.target.value })}>
              <option value="en">English</option>
              <option value="km">ខ្មែរ</option>
            </Select>
          </label>
          {field("timezone", "Time zone")}
        </div>
      </Card>
      </>}
    </div>
  );
}
