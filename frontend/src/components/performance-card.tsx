"use client";

import React, { useState } from "react";
import { AreaChart as AreaChartIcon, ArrowDownRight, ArrowUpRight, Table2 } from "lucide-react";
import { AreaChart, AreaPoint } from "@/components/area-chart";
import { useAuth } from "@/components/auth-provider";
import { Button, cn, Section, Th } from "@/components/ui";
import { formatDay } from "@/lib/i18n";

export const PERIODS = [
  { id: "today", label: "Today" },
  { id: "7d", label: "7 days" },
  { id: "30d", label: "30 days" },
  { id: "12m", label: "12 months" },
] as const;
export type Period = (typeof PERIODS)[number]["id"];

/** What backend/app/services/periods.py returns. */
export interface PeriodReport {
  period: Period;
  series: ({ date: string; hour?: string } & Record<string, string | number | undefined>)[];
  totals: Record<string, number>;
  change_pct: number | null;
}

export function PeriodSwitch({ value, onChange }: { value: Period; onChange: (p: Period) => void }) {
  const { tr } = useAuth();
  return (
    <div role="group" aria-label={tr("Period")} className="flex rounded-lg border border-border bg-muted/40 p-0.5">
      {PERIODS.map((p) => (
        <button
          key={p.id}
          type="button"
          aria-pressed={value === p.id}
          onClick={() => onChange(p.id)}
          className={cn(
            "khmer-safe cursor-pointer rounded-md px-2.5 py-1 text-xs font-medium whitespace-nowrap transition-colors sm:px-3",
            value === p.id ? "bg-card text-foreground shadow-sm ring-1 ring-border" : "text-muted-foreground hover:text-foreground"
          )}
        >
          {tr(p.label)}
        </button>
      ))}
    </div>
  );
}

/**
 * Area chart over a period, with totals, the change from the period before, and the same figures as a table.
 * At most two measures, with the same unit: two units never share one axis, so make a second card for the other.
 */
export function PerformanceCard({
  title,
  report,
  measures,
  format,
  formatAxis = format,
  className,
}: {
  title: string;
  report: PeriodReport;
  measures: { key: string; label: string }[];
  format: (v: number) => string;
  formatAxis?: (v: number) => string;
  className?: string;
}) {
  const { lang, tr } = useAuth();
  const [asTable, setAsTable] = useState(false);
  const { period, change_pct: change } = report;
  const series = measures.map((m, i) => ({ key: m.key, name: tr(m.label), color: `var(--series-${i + 1})` }));
  const points: AreaPoint[] = report.series.map((p) => ({
    label: p.hour ?? formatDay(p.date, lang, period === "12m" ? "month" : "short"),
    title: p.hour ? `${formatDay(p.date, lang, "full")} · ${p.hour}` : formatDay(p.date, lang, period === "12m" ? "month-year" : "full"),
    values: Object.fromEntries(measures.map((m) => [m.key, Number(p[m.key] ?? 0)])),
  }));

  return (
    <Section
      title={title}
      description={{ today: "By hour", "7d": "By day", "30d": "By day", "12m": "By month" }[period]}
      className={className}
      actions={
        <Button variant="ghost" size="sm" aria-pressed={asTable} onClick={() => setAsTable((v) => !v)}>
          {asTable ? <AreaChartIcon className="size-3.5" /> : <Table2 className="size-3.5" />}
          {tr(asTable ? "Show chart" : "Show table")}
        </Button>
      }
    >
      <dl className="mb-4 flex flex-wrap gap-x-8 gap-y-3">
        {series.map((s, i) => (
          <div key={s.key}>
            <dt className="khmer-safe flex items-center gap-2 text-xs text-muted-foreground">
              <span className="size-2.5 rounded-sm" style={{ background: s.color }} />
              {s.name}
            </dt>
            <dd className="mt-0.5 flex flex-wrap items-baseline gap-x-2 text-xl font-semibold tracking-tight text-foreground">
              {format(report.totals[s.key] ?? 0)}
              {i === 0 && change !== null ? (
                <span
                  data-tip={tr(period === "today" ? "Compared with yesterday up to this time" : "Complete days or months, compared with the period before")}
                  className={cn("inline-flex items-center gap-0.5 text-xs font-medium tracking-normal", change >= 0 ? "text-success" : "text-danger")}
                >
                  {change >= 0 ? <ArrowUpRight className="size-3.5" /> : <ArrowDownRight className="size-3.5" />}
                  {change >= 0 ? "+" : "−"}
                  {Math.abs(change)}%
                  <span className="khmer-safe font-normal text-muted-foreground">{tr(period === "today" ? "vs yesterday by now" : "vs previous period")}</span>
                </span>
              ) : null}
            </dd>
          </div>
        ))}
      </dl>
      {asTable ? (
        <div className="scrollbar-thin h-[280px] overflow-auto rounded-lg border border-border">
          <table className="w-full text-sm">
            <thead className="sticky top-0 bg-card">
              <tr className="border-b border-border text-left text-xs font-semibold text-muted-foreground">
                <Th>{tr(period === "12m" ? "Month" : period === "today" ? "Hour" : "Day")}</Th>
                {series.map((s) => (
                  <Th key={s.key} className="text-right">
                    {s.name}
                  </Th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {[...points].reverse().map((p) => (
                <tr key={p.title}>
                  <td className="khmer-safe px-2 py-2">{p.title}</td>
                  {series.map((s) => (
                    <td key={s.key} className="px-2 py-2 text-right tabular-nums">
                      {format(p.values[s.key])}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <AreaChart
          points={points}
          series={series}
          format={format}
          formatAxis={formatAxis}
          lastIsRunning
          ariaLabel={`${tr(title)}. ${tr("Use the left and right arrow keys to read each point.")}`}
        />
      )}
    </Section>
  );
}
