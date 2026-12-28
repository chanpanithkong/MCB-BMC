"use client";

import React from "react";
import Link from "next/link";
import { useAuth } from "@/components/auth-provider";
import { Badge, cn, statusTone } from "@/components/ui";
import { formatDateTime, formatDay } from "@/lib/i18n";
import { type FieldDef, RESOURCES, type Row } from "@/lib/resources";

export const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const DIGEST = /^[0-9a-f]{40,}$/i;
const CODE = /^[A-Z][A-Z0-9]*(_[A-Z0-9]+)*$/;
const INSTANT = /^\d{4}-\d\d-\d\dT\d\d:\d\d/;

/** "with_fallback" -> "With fallback" */
export function nameOf(key: string): string {
  const words = key.replaceAll("_", " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

export function Empty() {
  return <span className="text-muted-foreground">—</span>;
}

/** The value of one defined field, in the list and in the detail panel. */
export function FieldValue({ field: f, row, full = false }: { field: FieldDef; row: Row; full?: boolean }) {
  const { tr, ts, can, lang } = useAuth();
  const value = row[f.name];
  if (value === null || value === undefined || value === "" || (Array.isArray(value) && value.length === 0)) return <Empty />;
  if (f.ref) {
    const text = String(row[`${f.name}_label`] ?? `#${String(value).slice(0, 8)}`);
    if (full && f.ref in RESOURCES && can(f.ref))
      return (
        <Link href={`/${f.ref}?id=${value}`} className="font-medium text-primary hover:underline">
          {text}
        </Link>
      );
    return <>{text}</>;
  }
  if (f.kind === "bool") return <>{tr(value ? "Yes" : "No")}</>;
  if (f.kind === "day") return <span className="whitespace-nowrap">{formatDay(String(value), lang, "date")}</span>;
  if (f.kind === "time") return <span className="whitespace-nowrap tabular-nums">{formatDateTime(String(value), lang)}</span>;
  if (f.kind === "int") return <span className="tabular-nums">{String(value)}</span>;
  if (f.kind === "days") return <>{(value as number[]).map((d) => tr(WEEKDAYS[d])).join(", ")}</>;
  if (f.kind === "tags") {
    const items = value as string[];
    if (!full) return <>{items.slice(0, 3).join(", ") + (items.length > 3 ? ` +${items.length - 3}` : "")}</>;
    return (
      <span className="flex flex-wrap gap-1">
        {items.map((t, i) => (
          <span key={i} className="rounded-md border border-border bg-muted/60 px-1.5 py-0.5 text-xs break-all">
            {t}
          </span>
        ))}
      </span>
    );
  }
  if (f.kind === "map") return full ? <Facts data={value as Record<string, unknown>} raw /> : <>{Object.values(value as object).join(", ")}</>;
  const text = String(value);
  if (f.options) return <>{ts(text)}</>;
  if (DIGEST.test(text)) return <span className="font-mono text-xs break-all">{full ? text : `${text.slice(0, 10)}…`}</span>;
  // Two spaces inside a trading name are part of the name (FR-031)
  return <span className={full ? "break-words whitespace-pre-wrap" : "whitespace-pre"}>{text}</span>;
}

function Simple({ value }: { value: unknown }) {
  const { tr, ts, lang } = useAuth();
  if (value === null || value === undefined || value === "") return <Empty />;
  if (typeof value === "boolean") return <>{tr(value ? "Yes" : "No")}</>;
  if (typeof value === "number") return <span className="tabular-nums">{value.toLocaleString("en-US")}</span>;
  const text = String(value);
  if (INSTANT.test(text)) return <>{formatDateTime(text, lang)}</>;
  if (/^\d{4}-\d\d-\d\d$/.test(text)) return <>{formatDay(text, lang, "date")}</>;
  if (DIGEST.test(text)) return <span className="font-mono text-xs break-all">{text}</span>;
  return <span className="break-words whitespace-pre-wrap">{CODE.test(text) && text.length > 2 ? ts(text) : tr(text)}</span>;
}

/** Facts that only some records have: whatever the server adds is shown, never hidden because a screen does not know it. `raw` keeps the keys as they are. */
export function Facts({ data, raw = false }: { data: Record<string, unknown>; raw?: boolean }) {
  const { tr } = useAuth();
  const entries = Object.entries(data);
  if (entries.length === 0) return <Empty />;
  return (
    <dl className="grid grid-cols-1 gap-x-5 gap-y-2 text-sm sm:grid-cols-[minmax(8rem,auto)_1fr]">
      {entries.map(([key, value]) => (
        <React.Fragment key={key}>
          <dt className="text-muted-foreground khmer-safe">{raw ? key : tr(nameOf(key))}</dt>
          <dd className="min-w-0 khmer-safe">
            <AnyValue value={value} raw={raw} />
          </dd>
        </React.Fragment>
      ))}
    </dl>
  );
}

export function AnyValue({ value, raw = false }: { value: unknown; raw?: boolean }) {
  const { tr } = useAuth();
  if (Array.isArray(value)) {
    if (value.length === 0) return <span className="text-muted-foreground">{tr("None")}</span>;
    if (typeof value[0] === "object" && value[0] !== null) return <RowsTable rows={value as Record<string, unknown>[]} />;
    return (
      <span className="flex flex-wrap gap-1">
        {value.map((v, i) => (
          <span key={i} className="rounded-md border border-border bg-muted/60 px-1.5 py-0.5 text-xs">
            <Simple value={v} />
          </span>
        ))}
      </span>
    );
  }
  if (typeof value === "object" && value !== null) return <Facts data={value as Record<string, unknown>} raw={raw} />;
  return raw ? <span className="break-words">{String(value ?? "—")}</span> : <Simple value={value} />;
}

export function RowsTable({ rows }: { rows: Record<string, unknown>[] }) {
  const { tr } = useAuth();
  const keys = [...new Set(rows.flatMap((r) => Object.keys(r)))].filter((k) => k !== "id" && !k.endsWith("_id"));
  return (
    <div className="scrollbar-thin overflow-x-auto rounded-lg border border-border">
      <table className="w-full text-start text-xs">
        <thead className="bg-muted/50 text-muted-foreground">
          <tr>
            {keys.map((k) => (
              <th key={k} className="px-2.5 py-2 font-semibold khmer-safe">
                {tr(nameOf(k))}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {rows.map((r, i) => (
            <tr key={i} className="align-top">
              {keys.map((k) => (
                <td key={k} className="px-2.5 py-2">
                  <AnyValue value={r[k]} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function StateBadge({ state, className }: { state: string | null; className?: string }) {
  const { ts } = useAuth();
  if (!state) return null;
  return (
    <Badge tone={statusTone(state)} dot className={cn("capitalize", className)}>
      {ts(state).toLowerCase()}
    </Badge>
  );
}
