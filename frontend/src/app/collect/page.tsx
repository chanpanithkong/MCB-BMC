"use client";

import React, { useEffect, useState } from "react";
import { FileLock } from "lucide-react";
import { LanguageMenu } from "@/components/language-menu";
import { useAuth } from "@/components/auth-provider";
import { AnyValue, nameOf } from "@/components/resource/facts";
import { Button, Card, Notice } from "@/components/ui";
import { apiFetch } from "@/lib/api";

interface Released {
  purpose: string;
  fields: Record<string, unknown>;
  withheld: { field: string; reason: string }[];
  manifest_digest: string;
}

/** For the recipient of a disclosure, who has no account. The secret stands behind # and so never reaches a server log. */
export default function CollectPage() {
  const { tr, ts } = useAuth();
  const [token, setToken] = useState("");
  const [data, setData] = useState<Released | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setToken(window.location.hash.slice(1));
    window.history.replaceState(null, "", "/collect");
  }, []);

  const collect = async () => {
    setBusy(true);
    setError("");
    try {
      setData(await apiFetch<Released>("/disclosures/collect", { method: "POST", body: JSON.stringify({ token }) }));
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-background p-4 sm:p-6">
      <Card className="w-full max-w-xl space-y-5 p-6">
        <div className="flex items-start justify-between gap-3">
          <h1 className="flex items-center gap-2.5 text-lg font-semibold khmer-safe"><FileLock className="size-5 text-primary" /> {tr("Released personal data")}</h1>
          <LanguageMenu />
        </div>
        {error && <Notice tone="danger">{error}</Notice>}
        {data ? (
          <>
            <Notice tone="success">{tr("Save or print this page now. The link does not work a second time.")}</Notice>
            <dl className="grid grid-cols-1 gap-x-5 gap-y-2 text-sm sm:grid-cols-[minmax(9rem,auto)_1fr]">
              <dt className="text-muted-foreground khmer-safe">{tr("Purpose")}</dt>
              <dd>{ts(data.purpose)}</dd>
              {Object.entries(data.fields).map(([k, v]) => (
                <React.Fragment key={k}>
                  <dt className="text-muted-foreground khmer-safe">{tr(nameOf(k))}</dt>
                  <dd className="khmer-safe"><AnyValue value={v} /></dd>
                </React.Fragment>
              ))}
            </dl>
            {data.withheld.length > 0 && <Notice>{tr("{n} fields are not included, because they are not approved for this purpose.", { n: data.withheld.length })}</Notice>}
            <p className="font-mono text-[11px] break-all text-muted-foreground">SHA-256 {data.manifest_digest}</p>
            <Button className="no-print" variant="outline" onClick={() => window.print()}>{tr("Print")}</Button>
          </>
        ) : (
          <>
            <p className="text-sm text-muted-foreground khmer-safe">{tr("You can open this data once. Press the button when you are ready to save or print it.")}</p>
            {token ? <Button disabled={busy} onClick={collect}>{tr("Open the data")}</Button> : !error && <Notice tone="warning">{tr("The link is not complete. Open it exactly as you received it.")}</Notice>}
          </>
        )}
      </Card>
    </main>
  );
}
