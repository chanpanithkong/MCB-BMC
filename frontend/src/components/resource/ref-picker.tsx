"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Check, ChevronDown, Search, X } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { cn, useDismissPopover } from "@/components/ui";
import { apiFetch } from "@/lib/api";
import { RESOURCES } from "@/lib/resources";

export interface Choice {
  id: string;
  label: string;
  state?: string | null;
}

/** Places are chosen from the top: a district only among those of the chosen province. */
const ABOVE: Record<string, { path: string; label: string }> = {
  districts: { path: "provinces", label: "Province" },
  communes: { path: "districts", label: "District" },
  villages: { path: "communes", label: "Commune" },
};

function chainOf(path: string): { path: string; label: string }[] {
  const above = ABOVE[path];
  return above ? [...chainOf(above.path), above] : [];
}

interface PickerProps {
  path: string;
  value: string;
  label?: string | null;
  onChange: (id: string, label: string) => void;
  parent?: string;
  disabled?: boolean;
  id?: string;
  ariaLabel?: string;
  placeholder?: string;
}

/** One record of another list. The server searches, so lists of any length work. */
function Picker({ path, value, label, onChange, parent, disabled, id, ariaLabel, placeholder = "Choose..." }: PickerProps) {
  const { tr, ts } = useAuth();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [choices, setChoices] = useState<Choice[] | null>(null);
  const [error, setError] = useState("");
  const [known, setKnown] = useState<{ id: string; label: string } | null>(null);
  const box = useDismissPopover(open, useCallback(() => setOpen(false), []));

  useEffect(() => {
    if (!open) return;
    let current = true;
    const wait = setTimeout(() => {
      const query = new URLSearchParams({ limit: "50", ...(q.trim() ? { q: q.trim() } : {}), ...(parent ? { parent } : {}) });
      apiFetch<Choice[]>(`/lookups/${path}?${query}`)
        .then((rows) => current && (setChoices(rows), setError("")))
        .catch((e) => current && setError(e.message));
    }, q ? 250 : 0);
    return () => {
      current = false;
      clearTimeout(wait);
    };
  }, [open, q, path, parent]);

  // Chosen by a link from another record: only the reference is known, so the name is looked up
  const nameless = value !== "" && !label && known?.id !== value;
  useEffect(() => {
    if (!nameless || !(path in RESOURCES)) return;
    let current = true;
    apiFetch<Choice>(`/${path}/${value}`).then((r) => current && setKnown({ id: r.id, label: r.label })).catch(() => undefined);
    return () => {
      current = false;
    };
  }, [nameless, path, value]);

  const text = value ? (known?.id === value ? known.label : label) || `#${value.slice(0, 8)}` : tr(placeholder);
  return (
    <div ref={box} className="relative min-w-0">
      <button
        id={id}
        type="button"
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={ariaLabel ? `${ariaLabel}: ${text}` : undefined}
        onClick={() => {
          setQ("");
          setChoices(null);
          setOpen((v) => !v);
        }}
        className={cn(
          "flex h-9 w-full cursor-pointer items-center justify-between gap-2 rounded-lg border border-input bg-card px-3 text-start text-sm shadow-sm transition-colors hover:border-primary/40 focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/25 focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50",
          value ? "text-foreground" : "text-muted-foreground"
        )}
      >
        <span className="min-w-0 flex-1 truncate khmer-safe">{text}</span>
        <ChevronDown className="size-4 shrink-0 text-muted-foreground" />
      </button>
      {open && (
        <div className="absolute inset-x-0 z-[60] mt-1.5 min-w-60 overflow-hidden rounded-xl border border-border bg-popover text-popover-foreground shadow-xl">
          <div className="relative border-b border-border bg-muted/30 p-2">
            <Search className="pointer-events-none absolute top-1/2 start-4.5 size-3.5 -translate-y-1/2 text-muted-foreground" />
            <input
              autoFocus
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && e.preventDefault()}
              aria-label={tr("Search")}
              placeholder={tr("Search...")}
              className="h-8 w-full rounded-lg border border-input bg-card pe-2.5 ps-8 text-xs focus-visible:border-ring focus-visible:outline-none khmer-safe"
            />
          </div>
          <div role="listbox" className="max-h-56 overflow-y-auto p-1.5">
            {value && (
              <button type="button" onClick={() => { onChange("", ""); setOpen(false); }} className="flex w-full cursor-pointer items-center gap-2 rounded-lg px-2.5 py-2 text-start text-xs text-muted-foreground hover:bg-muted/65 khmer-safe">
                <X className="size-3.5" /> {tr("Clear")}
              </button>
            )}
            {error && <p className="px-2.5 py-3 text-xs text-danger khmer-safe">{error}</p>}
            {!error && choices === null && <p className="px-2.5 py-3 text-xs text-muted-foreground khmer-safe">{tr("Loading...")}</p>}
            {choices?.length === 0 && <p className="px-2.5 py-3 text-xs text-muted-foreground khmer-safe">{tr("No matching options")}</p>}
            {choices?.map((c) => (
              <button
                key={c.id}
                type="button"
                role="option"
                aria-selected={c.id === value}
                onClick={() => {
                  setKnown(c);
                  onChange(c.id, c.label);
                  setOpen(false);
                }}
                className={cn("flex w-full cursor-pointer items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-start text-[13px] khmer-safe", c.id === value ? "bg-accent font-semibold text-accent-foreground" : "hover:bg-muted/65")}
              >
                <span className="min-w-0 flex-1 truncate">{c.label}</span>
                {c.state && <span className="shrink-0 text-[10.5px] text-muted-foreground">{ts(c.state)}</span>}
                {c.id === value && <Check className="size-3.5 shrink-0 text-primary" />}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/** A picker with the levels above it. Another province empties the choices below it, so no place of the old one stays behind. */
export function RefPicker(props: PickerProps) {
  const { tr } = useAuth();
  const chain = chainOf(props.path);
  const [above, setAbove] = useState<string[]>([]);
  if (chain.length === 0) return <Picker {...props} />;
  return (
    <div className="space-y-2">
      {!props.disabled &&
        chain.map((level, i) => (
          <Picker
            key={level.path}
            path={level.path}
            value={above[i] ?? ""}
            parent={above[i - 1] || undefined}
            ariaLabel={tr(level.label)}
            placeholder={`${level.label}: all`}
            onChange={(id) => {
              setAbove([...above.slice(0, i), id]);
              if (props.value) props.onChange("", "");
            }}
          />
        ))}
      <Picker {...props} parent={above[chain.length - 1] || undefined} />
    </div>
  );
}
