"use client";

import React, { useEffect, useRef, useState } from "react";
import { Download, FileJson, Plus, Trash2 } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { WEEKDAYS } from "@/components/resource/facts";
import { RefPicker } from "@/components/resource/ref-picker";
import { Button, Field, Input, Select, Textarea } from "@/components/ui";
import type { ApiError } from "@/lib/api";
import { fromLocalInput, toLocalInput } from "@/lib/i18n";
import type { FieldDef, Row } from "@/lib/resources";

/** What the person typed, per field. Kept as text until it is sent. */
export type Draft = Record<string, unknown>;

const RIGHTS = [["V", "View"], ["C", "Create"], ["U", "Edit"], ["M", "Control"], ["A", "Authorize"]] as const;
export const MODULE_NAMES: Record<string, string> = {
  dashboard: "Dashboard", notifications: "Notifications", settings: "Settings", iam: "Staff access", geo: "Administrative geography", cus: "Applicant register", sit: "Business premises",
  app: "Application intake", rev: "Case review", lic: "Licence letters", ren: "Annual renewal", doc: "Document production", rpt: "Monthly reporting", mig: "Access migration",
  aud: "Oversight and retention", jur: "Jurisdiction policies", loc: "Languages and formats", gov: "Privacy and data governance", ops: "Enterprise operations",
};

export function emptyDraft(fields: FieldDef[], row?: Row | null): Draft {
  return Object.fromEntries(
    fields.map((f) => {
      const value = row ? (row[f.name] ?? (f.name === "rights" ? row.extra?.rights : undefined)) : f.default;
      if (f.kind === "tags") return [f.name, ((value as string[]) ?? []).join("\n")];
      if (f.kind === "map") return [f.name, Object.entries((value as Record<string, string>) ?? {})];
      if (f.kind === "days") return [f.name, value ?? []];
      if (f.kind === "bool") return [f.name, Boolean(value)];
      if (f.kind === "time") return [f.name, value ? toLocalInput(String(value)) : ""];
      return [f.name, value === null || value === undefined ? "" : String(value)];
    })
  );
}

function toSend(f: FieldDef, value: unknown): unknown {
  if (f.kind === "tags") return String(value).split("\n").map((t) => t.trim()).filter(Boolean);
  if (f.kind === "map") return Object.fromEntries((value as [string, string][]).filter(([k, v]) => k.trim() && v !== ""));
  if (f.kind === "days" || f.kind === "bool") return value;
  if (value === "") return null;
  if (f.kind === "int") return Number(value);
  if (f.kind === "time") return fromLocalInput(String(value));
  return value;
}

/** Everything for a new record or an action; with `before` only what differs from it. */
export function payloadOf(fields: FieldDef[], draft: Draft, before?: Draft): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const f of fields) {
    if (before && JSON.stringify(before[f.name]) === JSON.stringify(draft[f.name])) continue;
    const value = toSend(f, draft[f.name]);
    if (before || value !== null) out[f.name] = value;
  }
  return out;
}

function RightsEditor({ value, onChange }: { value: [string, string][]; onChange: (v: [string, string][]) => void }) {
  const { tr } = useAuth();
  const now = Object.fromEntries(value);
  return (
    <div className="scrollbar-thin overflow-x-auto rounded-lg border border-border">
      <table className="w-full text-xs">
        <thead className="bg-muted/50 text-muted-foreground">
          <tr>
            <th className="px-2.5 py-2 text-start khmer-safe">{tr("Module")}</th>
            {RIGHTS.map(([letter, name]) => (
              <th key={letter} className="px-2 py-2 khmer-safe">{tr(name)}</th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {Object.entries(MODULE_NAMES).map(([module, name]) => (
            <tr key={module}>
              <td className="px-2.5 py-1.5 khmer-safe">{tr(name)}</td>
              {RIGHTS.map(([letter, right]) => {
                const letters = now[module] ?? "";
                return (
                  <td key={letter} className="px-2 py-1.5 text-center">
                    <input
                      type="checkbox"
                      className="size-4"
                      aria-label={`${tr(name)}: ${tr(right)}`}
                      checked={letters.includes(letter)}
                      onChange={(e) => {
                        const next = RIGHTS.map(([l]) => l as string).filter((l) => (l === letter ? e.target.checked : letters.includes(l))).join("");
                        onChange(Object.entries({ ...now, [module]: next }).filter(([, v]) => v));
                      }}
                    />
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function MapEditor({ name, value, onChange }: { name: string; value: [string, string][]; onChange: (v: [string, string][]) => void }) {
  const { tr } = useAuth();
  const file = useRef<HTMLInputElement | null>(null);
  const [problem, setProblem] = useState("");
  const set = (i: number, at: 0 | 1, text: string) => onChange(value.map((pair, n) => (n === i ? (at === 0 ? [text, pair[1]] : [pair[0], text]) : pair)));
  const read = async (chosen?: File) => {
    if (!chosen) return;
    setProblem("");
    try {
      const data = JSON.parse(await chosen.text()) as Record<string, unknown>;
      onChange(Object.entries({ ...Object.fromEntries(value), ...Object.fromEntries(Object.entries(data).map(([k, v]) => [k, String(v)])) }));
    } catch {
      setProblem(tr("This file is no JSON list of texts."));
    }
  };
  const save = () => {
    const url = URL.createObjectURL(new Blob([JSON.stringify(Object.fromEntries(value), null, 1)], { type: "application/json" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: `${name}.json` });
    a.click();
    URL.revokeObjectURL(url);
  };
  return (
    <div className="space-y-2">
      <div className="scrollbar-thin max-h-64 space-y-1.5 overflow-y-auto">
        {value.map(([k, v], i) => (
          <div key={i} className="flex gap-1.5">
            <Input aria-label={tr("Key")} value={k} onChange={(e) => set(i, 0, e.target.value)} />
            <Input aria-label={tr("Text")} value={v} onChange={(e) => set(i, 1, e.target.value)} />
            <Button type="button" variant="outline" size="sm" className="h-9" aria-label={tr("Remove")} onClick={() => onChange(value.filter((_, n) => n !== i))}>
              <Trash2 className="size-3.5" />
            </Button>
          </div>
        ))}
      </div>
      <div className="flex flex-wrap gap-2">
        <Button type="button" variant="outline" size="sm" onClick={() => onChange([...value, ["", ""]])}><Plus className="size-3.5" /> {tr("Add line")}</Button>
        <Button type="button" variant="outline" size="sm" onClick={() => file.current?.click()}><FileJson className="size-3.5" /> {tr("Read from a JSON file")}</Button>
        {value.length > 0 && <Button type="button" variant="outline" size="sm" onClick={save}><Download className="size-3.5" /> {tr("Save as a JSON file")}</Button>}
        <input ref={file} type="file" accept="application/json,.json" aria-label={tr("Read from a JSON file")} className="hidden" onChange={(e) => { read(e.target.files?.[0]); e.target.value = ""; }} />
      </div>
      {problem && <p className="text-xs font-medium text-danger khmer-safe">{problem}</p>}
    </div>
  );
}

function FieldInput({ field: f, value, row, onChange, id }: { field: FieldDef; value: unknown; row?: Row | null; onChange: (v: unknown) => void; id: string }) {
  const { tr } = useAuth();
  if (f.ref) return <RefPicker id={id} ariaLabel={tr(f.label)} path={f.ref} value={String(value ?? "")} label={row?.[`${f.name}_label`] as string} onChange={(v) => onChange(v)} />;
  if (f.options)
    return (
      <Select id={id} aria-label={tr(f.label)} value={String(value ?? "")} onChange={(e) => onChange(e.target.value)}>
        <option value="">{tr("Choose...")}</option>
        {f.options.map((o) => (
          <option key={o} value={o}>{o === o.toUpperCase() ? o.replaceAll("_", " ") : o}</option>
        ))}
      </Select>
    );
  if (f.kind === "map") return f.name === "rights" ? <RightsEditor value={value as [string, string][]} onChange={onChange} /> : <MapEditor name={f.name} value={value as [string, string][]} onChange={onChange} />;
  if (f.kind === "days")
    return (
      <div className="flex flex-wrap gap-x-4 gap-y-1.5">
        {WEEKDAYS.map((day, n) => {
          const days = value as number[];
          return (
            <label key={day} className="inline-flex items-center gap-1.5 text-sm khmer-safe">
              <input type="checkbox" className="size-4" checked={days.includes(n)} onChange={(e) => onChange(e.target.checked ? [...days, n].sort() : days.filter((d) => d !== n))} />
              {tr(day)}
            </label>
          );
        })}
      </div>
    );
  if (f.kind === "long" || f.kind === "tags") return <Textarea id={id} value={String(value ?? "")} placeholder={f.kind === "tags" ? "One per line" : undefined} onChange={(e) => onChange(e.target.value)} />;
  const type = { day: "date", time: "datetime-local", int: "number", email: "email" }[f.kind as string] ?? "text";
  return <Input id={id} type={type} maxLength={f.max} min={f.min} step={f.kind === "int" ? 1 : undefined} value={String(value ?? "")} onChange={(e) => onChange(e.target.value)} />;
}

export function FormFields({ fields, draft, row, error, onChange, prefix }: { fields: FieldDef[]; draft: Draft; row?: Row | null; error?: ApiError | null; onChange: (d: Draft) => void; prefix: string }) {
  const { tr, lang, user } = useAuth();
  const wrong = Object.fromEntries((error?.fields ?? []).map((d) => [d.field.split(".")[0], (lang === "km" ? d.message_km : d.message_en) || tr("Check this entry")]));
  // NFR-34: after a refusal the cursor stands in the first field that is wrong
  useEffect(() => {
    const refused = new Set((error?.fields ?? []).map((d) => d.field.split(".")[0]));
    const first = fields.find((f) => refused.has(f.name));
    if (!first) return;
    const id = `${prefix}-${first.name}`;
    (document.getElementById(id) ?? document.querySelector<HTMLElement>(`[data-field="${id}"] :is(input, button)`))?.focus();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [error]);
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      {fields.map((f) => {
        const id = `${prefix}-${f.name}`;
        const set = (value: unknown) => onChange({ ...draft, [f.name]: value });
        if (f.kind === "bool")
          return (
            <label key={f.name} className="flex cursor-pointer items-start gap-2.5 self-center text-sm khmer-safe">
              <input id={id} type="checkbox" className="mt-1 size-4" aria-invalid={wrong[f.name] ? true : undefined} checked={Boolean(draft[f.name])} onChange={(e) => set(e.target.checked)} />
              <span>
                {tr(f.label)}
                {f.help && <span className="block text-xs text-muted-foreground">{tr(f.help)}</span>}
                {wrong[f.name] && <span className="block text-xs font-medium text-danger">{wrong[f.name]}</span>}
              </span>
            </label>
          );
        const wide = ["long", "map", "days", "tags"].includes(f.kind);
        return (
          <Field key={f.name} label={f.label} required={f.required && f.default === undefined} help={f.help} error={wrong[f.name]} htmlFor={id} className={wide ? "sm:col-span-2" : undefined}>
            <FieldInput id={id} field={f} value={draft[f.name]} row={row} onChange={set} />
          </Field>
        );
      })}
      {user && fields.some((f) => f.kind === "time") && <p className="text-xs text-muted-foreground sm:col-span-2 khmer-safe">{tr("Time zone")}: {user.time_zone}</p>}
    </div>
  );
}
