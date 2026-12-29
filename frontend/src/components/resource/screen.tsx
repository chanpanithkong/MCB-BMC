"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowDown, ArrowUp, ArrowUpDown, ChevronRight, History, Pencil, Plus, RefreshCw, Search, X } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { ActionDialog, RecordDialog } from "@/components/resource/dialogs";
import { RecordExtras, ToolbarExtras } from "@/components/resource/extras";
import { Facts, FieldValue, StateBadge } from "@/components/resource/facts";
import { RefPicker } from "@/components/resource/ref-picker";
import { Button, Card, cn, Drawer, Input, Notice, PageHeader, PaginationBar, Select } from "@/components/ui";
import { apiFetch, apiFetchPage } from "@/lib/api";
import { formatDateTime } from "@/lib/i18n";
import { NAV_GROUPS } from "@/lib/nav";
import { shownLabel, type ActionDef, RESOURCES, type Row } from "@/lib/resources";

const COLUMNS = 5;

/** Why a step is not possible now although the state allows it. The person can read the reason; the button stays off. */
function obstacle(path: string, action: ActionDef, row: Row): string {
  const extra = row.extra ?? {};
  if (path === "policy-versions" && action.name === "ratify" && ((extra.conflicts as unknown[]) ?? []).length > 1) return "The period overlaps with more than one ratified version. Change the dates first.";
  if (path === "service-sites" && action.name === "promote-site") {
    if (!row.health_at) return "No health report yet, so nobody knows whether this site is ready.";
    if (!extra.promotion_requested) return "Somebody has to request the promotion first.";
    if (row.site_role === "PRIMARY") return "This site writes already.";
  }
  return "";
}

function SortHead({ name, label, sort, onSort }: { name: string; label: string; sort: string; onSort: (s: string) => void }) {
  const { tr } = useAuth();
  const on = sort.replace(/^-/, "") === name;
  const Icon = !on ? ArrowUpDown : sort.startsWith("-") ? ArrowDown : ArrowUp;
  return (
    <th className="px-2 py-3 text-start" aria-sort={on ? (sort.startsWith("-") ? "descending" : "ascending") : undefined}>
      <button type="button" onClick={() => onSort(on && !sort.startsWith("-") ? `-${name}` : name)} className={cn("inline-flex cursor-pointer items-center gap-1 text-start khmer-safe hover:text-foreground", on && "text-primary")}>
        {tr(label)} <Icon className={cn("size-3 shrink-0", !on && "opacity-45")} />
      </button>
    </th>
  );
}

function Detail({ path, id, onClose, onChanged }: { path: string; id: string; onClose: () => void; onChanged: () => void }) {
  const { tr, can, lang } = useAuth();
  const def = RESOURCES[path];
  const [row, setRow] = useState<Row | null>(null);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const [action, setAction] = useState<ActionDef | null>(null);

  const load = useCallback(() => {
    apiFetch<Row>(`/${path}/${id}`).then((r) => { setRow(r); setError(""); }).catch((e) => setError(e.message));
  }, [path, id]);
  useEffect(load, [load]);

  const taken = (r: Row) => {
    setRow(r);
    onChanged();
  };
  const actions = row ? def.actions.filter((a) => can(path, a.letter) && (a.states === null || a.states.includes(row.state ?? ""))) : [];
  const editable = row && def.patch && can(path, "update") && (def.editable === null || def.editable.includes(row.state ?? ""));
  const { rights, checklist: _checklist, ...extra } = (row?.extra ?? {}) as Record<string, unknown>;
  if (path === "renewals") for (const shown of ["eligibility", "year", "changes"]) delete extra[shown];
  delete extra.has_policy;
  const facts = path === "roles" ? { rights, ...extra } : path === "policy-versions" ? {} : extra;

  return (
    <>
      <Drawer
        open
        onClose={() => !editing && !action && onClose()}
        title={row ? shownLabel(row.label) : tr(def.title)}
        badge={row && <StateBadge state={row.state} />}
        footer={
          (editable || actions.length > 0) && (
            <>
              {editable && <Button variant="outline" onClick={() => setEditing(true)}><Pencil className="size-3.5" /> {tr("Edit")}</Button>}
              {actions.map((a) => {
                const why = row ? obstacle(path, a, row) : "";
                return (
                  <Button key={a.name} variant={a.letter === "V" ? "outline" : "primary"} aria-disabled={why ? true : undefined} aria-describedby={why ? `why-${a.name}` : undefined} className={why ? "opacity-50" : undefined} onClick={() => !why && setAction(a)}>
                    {tr(a.label)}
                  </Button>
                );
              })}
            </>
          )
        }
      >
        {error && <Notice tone="danger">{error}</Notice>}
        {!row && !error && <p className="text-sm text-muted-foreground khmer-safe">{tr("Loading data...")}</p>}
        {row && (
          <>
            {actions.map((a) => {
              const why = obstacle(path, a, row);
              return why ? (
                <Notice key={a.name} tone="warning"><span id={`why-${a.name}`}>{tr(a.label)}: {tr(why)}</span></Notice>
              ) : null;
            })}
            <dl className="grid grid-cols-1 gap-x-5 gap-y-3 text-sm sm:grid-cols-[minmax(9rem,auto)_1fr]">
              {def.fields.filter((f) => f.name !== "rights" && !f.secret).map((f) => (
                <React.Fragment key={f.name}>
                  <dt className="text-muted-foreground khmer-safe">{tr(f.label)}</dt>
                  <dd className="min-w-0 khmer-safe"><FieldValue field={f} row={row} full /></dd>
                </React.Fragment>
              ))}
            </dl>
            <RecordExtras path={path} row={row} onChanged={() => { load(); onChanged(); }} />
            {Object.keys(facts).length > 0 && (
              <section className="border-t border-border pt-4">
                <h3 className="mb-3 text-sm font-semibold khmer-safe">{tr("More about this record")}</h3>
                <Facts data={facts} />
              </section>
            )}
            <section className="border-t border-border pt-4 text-xs text-muted-foreground khmer-safe">
              <p>{tr("Created")}: {formatDateTime(row.created_at, lang)}{row.created_by && ` · ${row.created_by}`}</p>
              {row.decided_at && <p>{tr("Last step")}: {formatDateTime(row.decided_at, lang)}{row.decided_by && ` · ${row.decided_by}`}</p>}
              <p>{tr("Reference")}: <span className="font-mono break-all select-all">{row.id}</span> · {tr("Version")} {row.row_version}</p>
              {path !== "events" && can("events") && (
                <Link href={`/events?q=${row.id}`} className="mt-2 inline-flex items-center gap-1.5 font-medium text-primary hover:underline"><History className="size-3.5" /> {tr("History of this record")}</Link>
              )}
            </section>
          </>
        )}
      </Drawer>
      {editing && row && <RecordDialog path={path} row={row} onClose={() => setEditing(false)} onSaved={(r) => { taken(r); setEditing(false); }} />}
      {action && row && <ActionDialog path={path} row={row} action={action} onClose={() => setAction(null)} onDone={taken} />}
    </>
  );
}

/** List, detail panel, forms and controlled steps of one resource. Everything it shows comes from lib/resources.json. */
export function ResourceScreen({ path }: { path: string }) {
  const { tr, ts, can, user } = useAuth();
  const def = RESOURCES[path];
  const params = useSearchParams();
  const router = useRouter();
  const query = params.toString();
  const [rows, setRows] = useState<Row[] | null>(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const [round, setRound] = useState(0);
  const [text, setText] = useState(params.get("q") ?? "");
  const allowed = can(path);

  const columns = useMemo(() => def.fields.filter((f) => f.listed).slice(0, COLUMNS), [def]);
  // Choices of other modules are offered only to people who may read those.
  const filters = useMemo(() => def.fields.filter((f) => (f.ref && f.ref in RESOURCES && can(f.ref)) || f.options || f.kind === "bool").slice(0, 3), [def, can]);
  const icon = NAV_GROUPS.flatMap((g) => g.items).find((i) => i.href === `/${path}`)?.icon;
  const sort = params.get("sort") ?? def.order;
  const page = Number(params.get("page") ?? 1);
  const pageSize = Number(params.get("page_size") ?? 25);
  const open = params.get("id");
  const creating = params.get("create") === "1" && def.creatable && can(path, "create") && !["batches", "evidence"].includes(path);

  // A link from another record names it in the address, such as ?create=1&customer_id=...
  const preset = Object.fromEntries(def.fields.filter((f) => f.write && f.ref && params.get(f.name)).map((f) => [f.name, params.get(f.name) as string]));

  // The address holds the search, so F5, the back button and a shared link show the same list.
  const go = useCallback(
    (change: Record<string, string | null>) => {
      const next = new URLSearchParams(query);
      for (const [k, v] of Object.entries(change)) if (v) next.set(k, v); else next.delete(k);
      const search = next.toString();
      router.replace(search ? `/${path}?${search}` : `/${path}`, { scroll: false });
    },
    [query, path, router]
  );

  const wanted = useMemo(() => {
    const p = new URLSearchParams(query);
    ["id", "create"].forEach((k) => p.delete(k));
    if (!p.has("page_size")) p.set("page_size", "25");
    return p.toString();
  }, [query]);

  useEffect(() => {
    if (!allowed) return;
    let current = true;
    apiFetchPage<Row>(`/${path}?${wanted}`)
      .then((d) => {
        if (!current) return;
        setRows(d.data);
        setTotal(d.meta.total);
        setError("");
      })
      .catch((e) => current && (setRows([]), setError(e.message)));
    return () => {
      current = false;
    };
  }, [path, wanted, round, allowed]);

  const q = params.get("q") ?? "";
  useEffect(() => setText(q), [q]);
  useEffect(() => {
    if (text === q) return;
    const wait = setTimeout(() => go({ q: text.trim() || null, page: null }), 350);
    return () => clearTimeout(wait);
  }, [text, q, go]);

  const reload = useCallback(() => setRound((n) => n + 1), []);
  const close = useCallback(() => go({ id: null }), [go]);
  if (!user) return null;
  if (!allowed) return <Notice tone="warning">{tr("Your role does not open this page. Ask an administrator when you need it.")}</Notice>;
  const filtered = Boolean(q || params.get("state") || filters.some((f) => params.get(f.name)));

  return (
    <div className="space-y-5">
      <PageHeader
        title={def.title}
        subtitle={def.purpose}
        icon={icon}
        action={
          <>
            <ToolbarExtras path={path} onChanged={reload} />
            {def.creatable && !["batches", "evidence"].includes(path) && can(path, "create") && (
              <Button onClick={() => go({ create: "1" })}><Plus className="size-4" /> {tr("New")}</Button>
            )}
          </>
        }
      />
      <Card className="p-4">
        <div className="mb-3 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
          <div className="relative self-start">
            <Search className="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input aria-label={tr("Search")} className="ps-9" placeholder="Search..." value={text} onChange={(e) => setText(e.target.value)} />
          </div>
          {def.states.length > 1 && (
            <Select aria-label={tr("Status")} value={params.get("state") ?? ""} onChange={(e) => go({ state: e.target.value || null, page: null })}>
              <option value="">{tr("Every status")}</option>
              {def.states.map((s) => <option key={s} value={s}>{ts(s)}</option>)}
            </Select>
          )}
          {filters.map((f) =>
            f.ref ? (
              <RefPicker key={f.name} path={f.ref} value={params.get(f.name) ?? ""} ariaLabel={tr(f.label)} placeholder={f.label} label={(rows ?? []).find((r) => r[f.name] === params.get(f.name))?.[`${f.name}_label`] as string} onChange={(v) => go({ [f.name]: v || null, page: null })} />
            ) : (
              <Select key={f.name} aria-label={tr(f.label)} value={params.get(f.name) ?? ""} onChange={(e) => go({ [f.name]: e.target.value || null, page: null })}>
                <option value="">{tr(f.label)}</option>
                {f.options ? f.options.map((o) => <option key={o} value={o}>{ts(o)}</option>) : [<option key="t" value="true">{tr("Yes")}</option>, <option key="f" value="false">{tr("No")}</option>]}
              </Select>
            )
          )}
          <div className="flex items-start gap-2">
            {filtered && <Button variant="outline" onClick={() => { setText(""); router.replace(`/${path}`); }}><X className="size-3.5" /> {tr("Clear filters")}</Button>}
            <Button variant="outline" aria-label={tr("Reload")} tooltip={tr("Reload")} onClick={reload}><RefreshCw className="size-3.5" /></Button>
          </div>
        </div>
        {error && <Notice tone="danger" className="mb-3">{error}</Notice>}
        <div className="scrollbar-thin relative overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-xs font-semibold text-muted-foreground">
                {columns.map((f) => (["tags", "map", "days"].includes(f.kind) ? <th key={f.name} className="px-2 py-3 text-start khmer-safe">{tr(f.label)}</th> : <SortHead key={f.name} name={f.name} label={f.label} sort={sort} onSort={(s) => go({ sort: s, page: null })} />))}
                {def.states.length > 0 && <SortHead name="state" label="Status" sort={sort} onSort={(s) => go({ sort: s, page: null })} />}
                <th className="w-8"><span className="sr-only">{tr("Open")}</span></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {rows?.map((r) => (
                <tr key={r.id} onClick={() => go({ id: r.id })} className="cursor-pointer transition-colors hover:bg-muted/50">
                  {columns.map((f) => (
                    <td key={f.name} className="max-w-44 truncate px-2 py-2.5 khmer-safe"><FieldValue field={f} row={r} /></td>
                  ))}
                  {def.states.length > 0 && <td className="px-2 py-2.5"><StateBadge state={r.state} /></td>}
                  <td className="py-2.5 pe-1 text-end">
                    <button type="button" aria-label={`${tr("Open")}: ${r.label}`} onClick={(e) => { e.stopPropagation(); go({ id: r.id }); }} className="grid size-7 cursor-pointer place-items-center rounded-md text-muted-foreground hover:bg-accent hover:text-foreground">
                      <ChevronRight className="size-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {rows === null && <p className="py-10 text-center text-sm text-muted-foreground khmer-safe">{tr("Loading data...")}</p>}
        {rows?.length === 0 && !error && <p className="py-10 text-center text-sm text-muted-foreground khmer-safe">{tr(filtered ? "Nothing matches this search." : "No records yet.")}</p>}
        <PaginationBar page={page} pageSize={pageSize} totalItems={total} totalPages={Math.max(1, Math.ceil(total / pageSize))} onPageChange={(p) => go({ page: String(p) })} onPageSizeChange={(s) => go({ page_size: String(s), page: null })} />
      </Card>
      {creating && <RecordDialog path={path} row={null} preset={preset} onClose={() => go({ create: null })} onSaved={(r) => { reload(); go({ create: null, id: r.id }); }} />}
      {open && <Detail key={open} path={path} id={open} onClose={close} onChanged={reload} />}
    </div>
  );
}
