"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/auth-provider";
import { Card, Notice } from "@/components/ui";

/** The identity provider of the authority sends the person back to this page. */
export default function SsoPage() {
  const { tr, signInStep } = useAuth();
  const [error, setError] = useState("");
  const once = useRef(false);

  useEffect(() => {
    if (once.current) return; // the code of the provider works a single time
    once.current = true;
    const q = new URLSearchParams(window.location.search);
    const code = q.get("code");
    const state = q.get("state");
    window.history.replaceState(null, "", "/login/sso");
    if (!code || !state) {
      setError(tr("The sign-in was cancelled."));
      return;
    }
    signInStep("/auth/sso/finish", { code, state })
      .then((next) => next.need === "activation" && setError(tr("Your account waits for an administrator to activate it.")))
      .catch((e) => setError(e.message));
  }, [signInStep, tr]);

  return (
    <main className="flex min-h-screen items-center justify-center bg-background p-6">
      <Card className="w-full max-w-sm space-y-4 p-6 text-sm">
        <h1 className="text-lg font-semibold khmer-safe">{tr("Single sign-on")}</h1>
        {error ? <Notice tone="danger">{error}</Notice> : <p className="text-muted-foreground khmer-safe">{tr("Signing you in...")}</p>}
        {error && <Link href="/login" className="inline-block text-primary hover:underline khmer-safe">{tr("Back to Sign In")}</Link>}
      </Card>
    </main>
  );
}
