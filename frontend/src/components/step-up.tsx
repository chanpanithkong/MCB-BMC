"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { Button, Field, Input, Modal, Notice } from "@/components/ui";
import { apiFetch, onStepUp, setTokens } from "@/lib/api";

/** Asks for the authenticator code when an approval or an export needs it, then lets the waiting request go on (FR-152). */
export function StepUpDialog() {
  const { tr } = useAuth();
  const [open, setOpen] = useState(false);
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const waiting = useRef<((ok: boolean) => void)[]>([]);

  const finish = useCallback((ok: boolean) => {
    waiting.current.forEach((go) => go(ok));
    waiting.current = [];
    setOpen(false);
  }, []);

  useEffect(() => {
    onStepUp(
      () =>
        new Promise<boolean>((resolve) => {
          waiting.current.push(resolve);
          setCode("");
          setError("");
          setOpen(true);
        })
    );
    return () => onStepUp(null);
  }, []);

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setBusy(true);
    try {
      const res = await apiFetch<{ access_token?: string; refresh_token?: string }>("/auth/step-up", { method: "POST", body: JSON.stringify({ code }) });
      if (res.access_token) setTokens(res.access_token, res.refresh_token);
      finish(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open={open} onClose={useCallback(() => finish(false), [finish])} title="Confirm with your authenticator" maxWidth="max-w-sm">
      <form onSubmit={send} className="space-y-4">
        <p className="text-sm text-muted-foreground khmer-safe">{tr("This step needs a fresh code from your authenticator app.")}</p>
        {error && <Notice tone="danger">{error}</Notice>}
        <Field label="Authenticator Code (6 digits)" htmlFor="step-up-code">
          <Input id="step-up-code" autoFocus inputMode="numeric" autoComplete="one-time-code" maxLength={6} className="h-10 font-mono tracking-widest" value={code} onChange={(e) => setCode(e.target.value)} required />
        </Field>
        <Button type="submit" className="w-full" disabled={busy}>
          <ShieldCheck className="size-4" /> {tr("Confirm")}
        </Button>
      </form>
    </Modal>
  );
}
