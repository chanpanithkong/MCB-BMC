"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { CircleCheck, ClipboardList } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { type Period, type PeriodReport, PerformanceCard, PeriodSwitch } from "@/components/performance-card";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/i18n";
import { NAV_GROUPS } from "@/lib/nav";
import { Card, Notice, PageHeader, Section, StatCard } from "@/components/ui";

interface Summary {
  kpis: { key: string; label: string; value: number; href: string }[];
  /** Provinces, districts, communes, villages; nothing for roles without the register of places. */
  places: number[] | null;
  scope: "authority" | "own";
  performance: PeriodReport;
  recent_activity: { action: string; actor: string; entity_id: string; created_at: string }[];
}

const PLACES = [["Provinces", "/provinces"], ["Districts", "/districts"], ["Communes", "/communes"], ["Villages", "/villages"]] as const;

export default function DashboardPage() {
  const { can, lang, tr } = useAuth();
  const router = useRouter();
  const allowed = can("dashboard");
  const [data, setData] = useState<Summary | null>(null);
  const [period, setPeriod] = useState<Period>("30d");
  const [err, setErr] = useState("");

  // Everybody arrives here after signing in; a role without the dashboard goes on to its first own page.
  useEffect(() => {
    if (allowed) return;
    const first = NAV_GROUPS.flatMap((g) => g.items).find((i) => can(i.module, i.letter));
    router.replace(first?.href ?? "/account");
  }, [allowed, can, router]);

  useEffect(() => {
    if (!allowed) return;
    let current = true; // a slow answer for an earlier period must not replace a newer one
    apiFetch<Summary>(`/dashboard/summary?period=${period}`)
      .then((d) => {
        if (!current) return;
        setData(d);
        setErr("");
      })
      .catch((e) => current && setErr(e.message));
    return () => {
      current = false;
    };
  }, [allowed, period]);

  if (!allowed) return null;

  return (
    <div className="space-y-5">
      <PageHeader title="Dashboard" subtitle="What waits for you, and what was done" action={<PeriodSwitch value={period} onChange={setPeriod} />} />
      {err && <Notice tone="danger">{err}</Notice>}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {(data?.kpis ?? []).map((k) => (
          <Link key={k.key} href={k.href} className="rounded-xl focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
            <StatCard label={k.label} value={k.value.toLocaleString("en-US")} accent={k.value ? "gold" : "success"} icon={k.value ? <ClipboardList className="size-4" /> : <CircleCheck className="size-4" />} />
          </Link>
        ))}
      </div>
      {data?.places && (
        <Card className="grid grid-cols-2 gap-px overflow-hidden bg-border sm:grid-cols-4">
          {PLACES.map(([name, href], i) => (
            <Link key={href} href={href} className="bg-card px-5 py-3.5 transition-colors hover:bg-accent/50">
              <span className="block text-xs text-muted-foreground khmer-safe">{tr(name)}</span>
              <span className="text-lg font-semibold tabular-nums">{data.places?.[i].toLocaleString("en-US")}</span>
            </Link>
          ))}
        </Card>
      )}
      {data && (
        <PerformanceCard
          title={data.scope === "own" ? "My recorded steps" : "Recorded steps of the authority"}
          report={data.performance}
          measures={[{ key: "actions", label: "Recorded steps" }]}
          format={(v) => v.toLocaleString("en-US")}
        />
      )}
      {data && (
        <Section title={data.scope === "own" ? "My last steps" : "Last steps of the authority"}>
          <ul className="divide-y divide-border text-sm">
            {data.recent_activity.map((a, i) => (
              <li key={i} className="flex flex-wrap items-center justify-between gap-x-3 py-2">
                <span className="min-w-0"><b className="font-medium">{a.action}</b> <span className="text-muted-foreground">· {a.actor}</span></span>
                <span className="text-xs whitespace-nowrap text-muted-foreground tabular-nums">{formatDateTime(a.created_at, lang)}</span>
              </li>
            ))}
            {data.recent_activity.length === 0 && <li className="py-6 text-center text-muted-foreground khmer-safe">{tr("No records found")}</li>}
          </ul>
        </Section>
      )}
    </div>
  );
}
