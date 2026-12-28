"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Activity, Users } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { type Period, type PeriodReport, PerformanceCard, PeriodSwitch } from "@/components/performance-card";
import { apiFetch, formatUSD } from "@/lib/api";
import { formatDateTime } from "@/lib/i18n";
import { NAV_GROUPS } from "@/lib/nav";
import { Card, PageHeader, StatCard } from "@/components/ui";

interface Kpi {
  key: string;
  label: string;
  value: number;
  format?: "number" | "usd" | "percent";
}

interface Summary {
  kpis: Kpi[];
  performance: PeriodReport;
  recent_activity: { action: string; entity_type: string; entity_id: string; created_at: string }[];
}

function fmt(k: Kpi) {
  if (k.format === "usd") return formatUSD(k.value);
  if (k.format === "percent") return `${k.value.toFixed(1)}%`;
  return k.value.toLocaleString("en-US");
}

export default function DashboardPage() {
  const { can, lang, t, tr } = useAuth();
  const router = useRouter();
  const allowed = can("dashboard");
  const [data, setData] = useState<Summary | null>(null);
  const [period, setPeriod] = useState<Period>("30d");
  const [err, setErr] = useState("");

  // Everybody arrives here after signing in; a role without the dashboard goes on to its first own page.
  useEffect(() => {
    if (allowed) return;
    const first = NAV_GROUPS.flatMap((g) => g.items).find((i) => can(i.module));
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
      <PageHeader title={t.nav.dashboard} subtitle={tr("Key figures and recent activity")} action={<PeriodSwitch value={period} onChange={setPeriod} />} />
      {err && <Card className="p-4 text-sm text-rose-600">{err}</Card>}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {(data?.kpis ?? []).map((k) => (
          <StatCard key={k.key} label={tr(k.label)} value={fmt(k)} icon={<Users className="size-4" />} />
        ))}
      </div>
      {/* Replace the measures with the main figures of the SRS, e.g. revenue and cost with format={formatUSD}. */}
      {data && (
        <PerformanceCard
          title="Activity"
          report={data.performance}
          measures={[{ key: "actions", label: "Recorded actions" }]}
          format={(v) => v.toLocaleString("en-US")}
        />
      )}
      <Card className="p-4">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold">
          <Activity className="size-4 text-primary" /> {tr("Recent Activity")}
        </h2>
        <ul className="divide-y divide-border text-sm">
          {(data?.recent_activity ?? []).map((a, i) => (
            <li key={i} className="flex items-center justify-between gap-3 py-2">
              <span>
                <b className="font-medium">{a.action}</b> · {a.entity_type}
              </span>
              <span className="text-xs text-muted-foreground tabular-nums whitespace-nowrap">{formatDateTime(a.created_at, lang)}</span>
            </li>
          ))}
          {data && data.recent_activity.length === 0 && <li className="py-6 text-center text-muted-foreground">{t.common.empty}</li>}
        </ul>
      </Card>
    </div>
  );
}
