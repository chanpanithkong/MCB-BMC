"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Calculator, CircleHelp, Download, FileText, GitCompare, ListChecks, Loader2, Plus, Upload } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { AnyValue, Facts, nameOf, RowsTable, StateBadge } from "@/components/resource/facts";
import { RefPicker } from "@/components/resource/ref-picker";
import { Button, Field, Input, Modal, Notice, Textarea } from "@/components/ui";
import { API_BASE, ApiError, apiFetch, downloadFile, fetchBlob } from "@/lib/api";
import { fromLocalInput, toLocalInput } from "@/lib/i18n";
import type { Row } from "@/lib/resources";

/** A small window with a form on top and the answer of the server below it. */
function Tool({ title, icon, button, submit, onRun, children, variant = "outline" }: { title: string; icon: React.ReactNode; button: string; submit: string; onRun: () => Promise<React.ReactNode>; children: React.ReactNode; variant?: "outline" | "primary" }) {
  const { tr } = useAuth();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [answer, setAnswer] = useState<React.ReactNode>(null);
  const run = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setAnswer(null);
    try {
      setAnswer(await onRun());
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError(0, "ERR", String(err)));
    } finally {
      setBusy(false);
    }
  };
  const details = error?.details as Record<string, unknown> | Record<string, unknown>[] | undefined;
  return (
    <>
      <Button type="button" variant={variant} onClick={() => { setAnswer(null); setError(null); setOpen(true); }}>{icon} {tr(button)}</Button>
      <Modal open={open} onClose={() => setOpen(false)} title={title} maxWidth="max-w-xl">
        <form onSubmit={run} className="space-y-4">
          {children}
          {error && (
            <Notice tone="danger" className="space-y-2">
              <p>{error.message}</p>
              {details && (Array.isArray(details) ? details.length > 0 && !("message_en" in details[0]) && Object.keys(details[0]).length > 1 && <RowsTable rows={details.slice(0, 50)} /> : <Facts data={details} />)}
            </Notice>
          )}
          {answer}
          <div className="flex justify-end gap-2 border-t border-border pt-4">
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>{tr("Close")}</Button>
            <Button type="submit" disabled={busy}>{busy && <Loader2 className="size-4 animate-spin" />} {tr(submit)}</Button>
          </div>
        </form>
      </Modal>
    </>
  );
}

function BatchUpload({ onChanged }: { onChanged: () => void }) {
  const { tr } = useAuth();
  const [file, setFile] = useState<File | null>(null);
  const [taken, setTaken] = useState("");
  const send = async () => {
    const form = new FormData();
    form.append("file", file as File);
    form.append("captured_at", fromLocalInput(taken));
    const batch = await apiFetch<{ existing: boolean; file_digest: string }>("/batches/upload", { method: "POST", body: form });
    onChanged();
    return (
      <Notice tone={batch.existing ? "warning" : "success"}>
        {tr(batch.existing ? "This snapshot is here already. No second batch was made." : "The snapshot is saved. Open it and press Stage.")}
        <span className="mt-1 block font-mono text-xs break-all">SHA-256 {batch.file_digest}</span>
      </Notice>
    );
  };
  return (
    <Tool title="Upload a snapshot of the old database" button="Upload snapshot" submit="Upload" icon={<Upload className="size-4" />} variant="primary" onRun={send}>
      <p className="text-sm text-muted-foreground khmer-safe">{tr("Upload a copy of the Access file (.mdb or .accdb). It is only read; the original is never changed.")}</p>
      <Field label="File" required htmlFor="batch-file"><Input id="batch-file" type="file" accept=".mdb,.accdb,.zip,.json" className="h-auto py-2" onChange={(e) => setFile(e.target.files?.[0] ?? null)} required /></Field>
      <Field label="Copy made at" required htmlFor="batch-time"><Input id="batch-time" type="datetime-local" value={taken} onChange={(e) => setTaken(e.target.value)} required /></Field>
    </Tool>
  );
}

function PlaceFiles({ onChanged }: { onChanged: () => void }) {
  const { tr, can } = useAuth();
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const read = async () => {
    const form = new FormData();
    form.append("file", file as File);
    const done = await apiFetch<Record<string, unknown>>("/geography/import", { method: "POST", body: form });
    onChanged();
    return <Notice tone="success"><Facts data={done} /></Notice>;
  };
  return (
    <>
      <Button variant="outline" onClick={() => downloadFile("/geography/export", "places.xlsx").then(() => setError(""), (e) => setError(e.message))}><Download className="size-4" /> {tr("Excel")}</Button>
      {error && <span className="text-xs text-danger khmer-safe">{error}</span>}
      {can("geo", "manage") && (
        <Tool title="Read places from Excel" button="Read from Excel" submit="Read file" icon={<Upload className="size-4" />} onRun={read}>
          <p className="text-sm text-muted-foreground khmer-safe">{tr("Use the layout of the Excel export. New places come in as drafts; places that are here already stay as they are. One wrong line stops the whole file.")}</p>
          <Field label="File" required htmlFor="places-file"><Input id="places-file" type="file" accept=".xlsx" className="h-auto py-2" onChange={(e) => setFile(e.target.files?.[0] ?? null)} required /></Field>
        </Tool>
      )}
    </>
  );
}

function OfficeField({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  const { tr } = useAuth();
  return <Field label="Jurisdiction" required><RefPicker path="jurisdictions" ariaLabel={tr("Jurisdiction")} value={value} onChange={(v) => onChange(v)} /></Field>;
}

function PolicyFinder() {
  const [office, setOffice] = useState("");
  const [scope, setScope] = useState("MONEY_CHANGER");
  const [at, setAt] = useState(() => toLocalInput(new Date().toISOString()));
  const find = async () => <Facts data={await apiFetch<Record<string, unknown>>(`/policy-versions/resolve?${new URLSearchParams({ jurisdiction_id: office, licence_scope: scope, at: fromLocalInput(at) })}`)} />;
  return (
    <Tool title="Which policy applies at a moment?" button="Which policy applies?" submit="Find" icon={<CircleHelp className="size-4" />} onRun={find}>
      <OfficeField value={office} onChange={setOffice} />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Field label="Licence scope" required htmlFor="scope"><Input id="scope" value={scope} onChange={(e) => setScope(e.target.value)} required /></Field>
        <Field label="Moment" required htmlFor="moment"><Input id="moment" type="datetime-local" value={at} onChange={(e) => setAt(e.target.value)} required /></Field>
      </div>
    </Tool>
  );
}

function Totals() {
  const { tr } = useAuth();
  const [text, setText] = useState("");
  const add = async () => {
    const done = await apiFetch<{ rows: Record<string, unknown>[]; totals: Record<string, string> }>("/currency-rules/totals", { method: "POST", body: JSON.stringify({ amounts: text.split("\n").map((t) => t.trim()).filter(Boolean) }) });
    return (
      <div className="space-y-3">
        <RowsTable rows={done.rows} />
        <h3 className="text-sm font-semibold khmer-safe">{tr("One total per currency")}</h3>
        <Facts data={done.totals} raw />
      </div>
    );
  };
  return (
    <Tool title="Add up amounts" button="Add up amounts" submit="Add up" icon={<Calculator className="size-4" />} onRun={add}>
      <Field label="Amounts" required help="One per line with its currency, such as 10.13 USD. Different currencies are never added together." htmlFor="amounts">
        <Textarea id="amounts" rows={5} value={text} onChange={(e) => setText(e.target.value)} required />
      </Field>
    </Tool>
  );
}

function ReleaseCheck() {
  const { tr } = useAuth();
  const [office, setOffice] = useState("");
  const [form, setForm] = useState("LICENCE_LETTER");
  const check = async () => {
    await apiFetch("/template-reviews/release-check", { method: "POST", body: JSON.stringify({ jurisdiction_id: office, form_kind: form }) });
    return <Notice tone="success">{tr("Every required proof is signed. This document may be released.")}</Notice>;
  };
  return (
    <Tool title="May this document be released?" button="Check release" submit="Check" icon={<ListChecks className="size-4" />} onRun={check}>
      <OfficeField value={office} onChange={setOffice} />
      <Field label="Document" required help="Form kind of the template, such as LICENCE_LETTER" htmlFor="form-kind"><Input id="form-kind" value={form} onChange={(e) => setForm(e.target.value)} required /></Field>
    </Tool>
  );
}

function IntakeFields() {
  const { tr } = useAuth();
  const [office, setOffice] = useState("");
  const show = async () => {
    const { fields } = await apiFetch<{ fields: Record<string, unknown>[] }>(`/data-policies/intake-schema?jurisdiction_id=${office}`);
    return fields.length ? <RowsTable rows={fields} /> : <Notice tone="warning">{tr("No published policy yet, so intake may ask for nothing.")}</Notice>;
  };
  return (
    <Tool title="What may intake ask for?" button="Approved fields" submit="Show" icon={<ListChecks className="size-4" />} onRun={show}>
      <OfficeField value={office} onChange={setOffice} />
    </Tool>
  );
}

function WriterState() {
  const { tr } = useAuth();
  const [state, setState] = useState<{ can_issue: boolean; reason: string | null } | null>(null);
  useEffect(() => {
    apiFetch<{ can_issue: boolean; reason: string | null }>("/service-sites/writer").then(setState).catch(() => undefined);
  }, []);
  if (!state) return null;
  return <Notice tone={state.can_issue ? "success" : "warning"} className="py-1.5 text-xs">{state.can_issue ? tr("This installation may issue letters.") : `${tr("This installation may not issue letters now.")} ${state.reason ? tr(state.reason) : ""}`}</Notice>;
}

function PaymentTotals() {
  const { tr } = useAuth();
  const show = async () => {
    const done = await apiFetch<{ payments: number; totals: Record<string, string> }>("/receipts/totals");
    return done.payments ? <Facts data={done.totals} raw /> : <Notice>{tr("No payment is recorded. Collection stays off until finance approves it.")}</Notice>;
  };
  return (
    <Tool title="Recorded payments" button="Payment totals" submit="Show" icon={<Calculator className="size-4" />} onRun={show}>
      <p className="text-sm text-muted-foreground khmer-safe">{tr("One total per currency. Different currencies are never added together.")}</p>
    </Tool>
  );
}

function OldReport() {
  const { tr } = useAuth();
  const show = async () => {
    const { rows, ...sums } = await apiFetch<{ rows: Record<string, unknown>[] }>("/monthly-rows/legacy-comparison");
    return (
      <div className="space-y-3">
        <Facts data={sums} />
        {rows.length > 0 && <RowsTable rows={rows.slice(0, 200)} />}
      </div>
    );
  };
  return (
    <Tool title="Compare with the report of the old database" button="Old report" submit="Show" icon={<GitCompare className="size-4" />} onRun={show}>
      <p className="text-sm text-muted-foreground khmer-safe">{tr("The old report listed every letter with status 0 whose applicant, province, district and commune were known, and had no month. Use it only to check the migration; the monthly totals do not come from it.")}</p>
    </Tool>
  );
}

/** Buttons that only one list has. */
export function ToolbarExtras({ path, onChanged }: { path: string; onChanged: () => void }) {
  const { can } = useAuth();
  if (path === "batches") return can(path, "create") ? <BatchUpload onChanged={onChanged} /> : null;
  if (["provinces", "districts", "communes", "villages"].includes(path)) return <PlaceFiles onChanged={onChanged} />;
  if (path === "policy-versions") return <PolicyFinder />;
  if (path === "currency-rules") return <Totals />;
  if (path === "template-reviews") return can("jurisdictions") ? <ReleaseCheck /> : null;
  if (path === "data-policies") return <IntakeFields />;
  if (path === "service-sites") return <WriterState />;
  if (path === "receipts") return <PaymentTotals />;
  if (path === "monthly-rows") return <OldReport />;
  return null;
}

function ProofButton({ id }: { id: string }) {
  const { tr } = useAuth();
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => () => { if (url) URL.revokeObjectURL(url); }, [url]);
  const show = async () => {
    setBusy(true);
    setError("");
    try {
      setUrl(URL.createObjectURL(await fetchBlob(`/template-reviews/${id}/proof`)));
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <section className="space-y-3 border-t border-border pt-4">
      <h3 className="text-sm font-semibold khmer-safe">{tr("Proof with the longest name and address")}</h3>
      {error && <Notice tone="danger">{error}</Notice>}
      {url ? (
        <>
          <iframe src={url} title={tr("Proof")} className="h-[70vh] w-full rounded-lg border border-border" />
          <a href={url} download={`proof_${id.slice(0, 8)}.pdf`} className="inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:underline khmer-safe"><Download className="size-4" /> {tr("Save the PDF")}</a>
          <p className="text-xs text-muted-foreground khmer-safe">{tr("Print at 100% to judge the real size.")}</p>
        </>
      ) : (
        <Button variant="outline" onClick={show} disabled={busy}>{busy ? <Loader2 className="size-4 animate-spin" /> : <FileText className="size-4" />} {tr("Show the proof")}</Button>
      )}
    </section>
  );
}

/** Old and new obligations of a policy next to each other (UI-JUR-02). */
function PolicyChanges({ row }: { row: Row }) {
  const { tr } = useAuth();
  const extra = row.extra as { previous_version: number | null; changes: { class_code: string; field: string; old: unknown; new: unknown }[]; conflicts: number[] } | undefined;
  if (!extra) return null;
  return (
    <section className="space-y-3 border-t border-border pt-4">
      <h3 className="text-sm font-semibold khmer-safe">{extra.previous_version ? tr("Compared with version {n}", { n: extra.previous_version }) : tr("First version: nothing to compare with")}</h3>
      {extra.conflicts.length > 0 && <Notice tone="warning">{tr("The period overlaps with ratified version {n}.", { n: extra.conflicts.join(", ") })}</Notice>}
      {extra.changes.length === 0 ? (
        <p className="text-sm text-muted-foreground khmer-safe">{tr("No obligation changes.")}</p>
      ) : (
        <div className="scrollbar-thin overflow-x-auto rounded-lg border border-border">
          <table className="w-full text-start text-xs">
            <thead className="bg-muted/50 text-muted-foreground">
              <tr>{["Class", "Obligation", "Old", "New"].map((h) => <th key={h} className="px-2.5 py-2 font-semibold khmer-safe">{tr(h)}</th>)}</tr>
            </thead>
            <tbody className="divide-y divide-border">
              {extra.changes.map((c) => (
                // Every changed line can be reached with Tab, so a screen reader reads the old value before the new one
                <tr key={`${c.class_code}-${c.field}`} tabIndex={0} className="align-top focus-visible:bg-accent focus-visible:outline-none">
                  <td className="px-2.5 py-2 font-medium">{c.class_code}</td>
                  <td className="px-2.5 py-2 khmer-safe">{tr(nameOf(c.field))}</td>
                  <td className="px-2.5 py-2 text-muted-foreground"><AnyValue value={c.old} /></td>
                  <td className="px-2.5 py-2"><AnyValue value={c.new} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

interface Position {
  requirement_id: string;
  item_code: string;
  name_en: string;
  name_kh: string;
  mandatory: boolean;
  status: string;
  evidence_id: string | null;
  file_name: string | null;
  scan_result: string | null;
  reject_reason: string | null;
}

/** The checklist of an application: what is there, what is missing, and a button to hand in each file. */
function Checklist({ row, onChanged }: { row: Row; onChanged: () => void }) {
  const { tr, can, lang } = useAuth();
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const list = (row.extra?.checklist ?? []) as Position[];
  const open = ["DRAFT", "RETURNED"].includes(row.state ?? "") && can("evidence", "create");
  const send = async (position: Position, file?: File) => {
    if (!file) return;
    setBusy(position.requirement_id);
    setError("");
    const form = new FormData();
    form.append("application_id", row.id);
    form.append("requirement_id", position.requirement_id);
    form.append("file", file);
    try {
      const saved = await apiFetch<Row>("/evidence/upload", { method: "POST", body: form });
      if (saved.scan_result === "INFECTED") setError(tr("The scanner found malware in this file. It was not kept."));
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy("");
    }
  };
  return (
    <section className="space-y-3 border-t border-border pt-4">
      <h3 className="text-sm font-semibold khmer-safe">{tr("Evidence of the checklist")}</h3>
      {error && <Notice tone="danger">{error}</Notice>}
      {list.length === 0 && <Notice tone="warning">{tr("No checklist is published for this year and kind of request.")}</Notice>}
      <ul className="divide-y divide-border rounded-lg border border-border">
        {list.map((p) => (
          <li key={p.requirement_id} className="flex flex-wrap items-center gap-x-3 gap-y-2 px-3 py-2.5 text-sm">
            <div className="min-w-0 flex-1 basis-48">
              <p className="font-medium khmer-safe">{lang === "km" ? p.name_kh : p.name_en}{!p.mandatory && <span className="font-normal text-muted-foreground"> · {tr("optional")}</span>}</p>
              {p.file_name && <p className="text-xs break-all text-muted-foreground">{p.file_name}</p>}
              {p.status === "DRAFT" && p.scan_result === "NOT_SCANNED" && <p className="text-xs text-warning khmer-safe">{tr("Waits for the malware scan")}</p>}
              {p.reject_reason && p.status === "REJECTED" && <p className="text-xs text-danger khmer-safe">{p.reject_reason}</p>}
            </div>
            <StateBadge state={p.status === "DRAFT" ? "TO_CHECK" : p.status} />
            <div className="flex gap-2">
              {p.evidence_id && can("evidence") && <Link href={`/evidence?id=${p.evidence_id}`} className="inline-flex h-8 items-center rounded-lg border border-border px-3 text-xs font-medium hover:bg-muted/60 khmer-safe">{tr("Look at it")}</Link>}
              {open && (
                <label className="inline-flex h-8 cursor-pointer items-center gap-1.5 rounded-lg border border-primary/40 px-3 text-xs font-medium text-primary focus-within:ring-2 focus-within:ring-ring/25 hover:bg-accent khmer-safe">
                  {busy === p.requirement_id ? <Loader2 className="size-3.5 animate-spin" /> : <Upload className="size-3.5" />} {tr(p.evidence_id ? "Other file" : "Upload")}
                  <input type="file" accept=".pdf,.jpg,.jpeg,.png" disabled={busy !== ""} aria-label={`${tr("Upload")}: ${lang === "km" ? p.name_kh : p.name_en}`} className="sr-only" onChange={(e) => { send(p, e.target.files?.[0]); e.target.value = ""; }} />
                </label>
              )}
            </div>
          </li>
        ))}
      </ul>
      {open && list.length > 0 && <p className="text-xs text-muted-foreground khmer-safe">{tr("PDF, JPG or PNG up to 10 MB. Look at each file and accept it; only accepted files count.")}</p>}
    </section>
  );
}

/** Opens a stored file in a new tab through a link that works for two minutes. */
async function openStored(link: string, file: string) {
  const tab = window.open("", "_blank");       // before the request, otherwise the browser blocks it as a pop-up
  try {
    const { grant } = await apiFetch<{ grant: string }>(link, { method: "POST" });
    const address = `${API_BASE}${file}?grant=${encodeURIComponent(grant)}`;
    if (tab) {
      tab.opener = null;
      tab.location.href = address;
    } else window.location.href = address;
  } catch (e) {
    tab?.close();
    throw e;
  }
}

const PAPERS: Record<string, { button: string; note: string; letter: string }> = {
  certificates: { button: "Open the preview", note: "The preview is marked and not valid. The original comes from a print job.", letter: "view" },
  "print-jobs": { button: "Open the original", note: "Print it at 100%. The original can be opened for 15 minutes, for example after a paper jam. Afterwards only marked copies are possible.", letter: "manage" },
  reprints: { button: "Open the marked copy", note: "Print it at 100%.", letter: "manage" },
  exports: { button: "Download the file", note: "The file can be fetched for 15 minutes after the export. The report itself stays.", letter: "create" },
};

function isOpen(path: string, row: Row): boolean {
  if (path === "certificates") return row.state === "RENDERED";
  if (path === "reprints") return row.state === "APPROVED";
  if (path === "exports") return row.state === "READY" && Date.now() < Date.parse(String(row.valid_until));
  return row.state === "RELEASED" || (row.state === "PRINTED" && Date.now() < Date.parse(String(row.printed_at)) + 15 * 60_000);
}

/** The PDF of a certificate, a print job or a copy, and the file of an export. */
function Paper({ path, row, onChanged }: { path: string; row: Row; onChanged: () => void }) {
  const { tr, can } = useAuth();
  const [error, setError] = useState("");
  const paper = PAPERS[path];
  if (!isOpen(path, row) || !can(path, paper.letter)) return null;
  const show = () => openStored(`/${path}/${row.id}/link`, "/documents/file").then(() => { setError(""); onChanged(); }, (e) => setError(e instanceof Error ? e.message : String(e)));
  return (
    <section className="space-y-2 border-t border-border pt-4">
      {error && <Notice tone="danger">{error}</Notice>}
      <Button onClick={show}>{path === "exports" ? <Download className="size-4" /> : <FileText className="size-4" />} {tr(paper.button)}</Button>
      <p className="text-xs text-muted-foreground khmer-safe">{tr(paper.note)}</p>
    </section>
  );
}

function OpenFile({ row }: { row: Row }) {
  const { tr, can } = useAuth();
  const [error, setError] = useState("");
  if (!row.object_key || !(can("customers") || can("lic", "manage"))) return null;
  const show = () => openStored(`/evidence/${row.id}/link`, "/evidence/file").then(() => setError(""), (e) => setError(e instanceof Error ? e.message : String(e)));
  return (
    <section className="space-y-2 border-t border-border pt-4">
      {error && <Notice tone="danger">{error}</Notice>}
      {row.scan_result === "CLEAN" ? (
        <Button variant="outline" onClick={show}><FileText className="size-4" /> {tr("Open the file")}</Button>
      ) : (
        <Notice tone="warning">{tr("This file can be opened when the malware scanner has cleared it.")}</Notice>
      )}
    </section>
  );
}

interface Part {
  path: string;
  action: string;
  button: string;
  open: string[];
  row: Row;
}

/** What has to be looked at before a renewal can be submitted: owner and store, the year, and each changed field side by side. */
function RenewalParts({ row, onChanged }: { row: Row; onChanged: () => void }) {
  const { tr, can } = useAuth();
  const [parts, setParts] = useState<Part[]>([]);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [round, setRound] = useState(0);
  useEffect(() => {
    let live = true;
    const load = async (path: string, action: string, button: string, open: string[]) => (await apiFetch<Row[]>(`/${path}?renewal_id=${row.id}&page_size=20`)).map((r) => ({ path, action, button, open, row: r }));
    Promise.all([load("eligibility", "check", "Check owner and store", ["DRAFT"]), load("year-links", "validate", "Validate the year", ["DRAFT"]), load("renewal-diffs", "acknowledge", "Acknowledge", ["DRAFT"])])
      .then((all) => live && setParts(all.flat()))
      .catch((e) => live && setError(e instanceof Error ? e.message : String(e)));
    return () => {
      live = false;
    };
  }, [row.id, row.row_version, round]);
  const work = ["LINKED", "CHECKED"].includes(row.state ?? "");
  const run = async (p: Part) => {
    setBusy(p.row.id);
    setError("");
    try {
      await apiFetch(`/${p.path}/${p.row.id}/${p.action}`, { method: "POST", body: JSON.stringify({ row_version: p.row.row_version, parameters: {} }) });
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy("");
      setRound((n) => n + 1);
    }
  };
  if (parts.length === 0 && !error) return null;
  return (
    <section className="space-y-3 border-t border-border pt-4">
      <h3 className="text-sm font-semibold khmer-safe">{tr("Comparison with the old letter")}</h3>
      {error && <Notice tone="danger">{error}</Notice>}
      <ul className="divide-y divide-border rounded-lg border border-border">
        {parts.map((p) => (
          <li key={p.row.id} className="space-y-2 px-3 py-2.5 text-sm">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
              <Link href={`/${p.path}?id=${p.row.id}`} className="min-w-0 flex-1 basis-40 font-medium text-primary hover:underline khmer-safe">
                {tr(p.path === "eligibility" ? "Owner and store" : p.path === "year-links" ? "Licence year" : nameOf(String(p.row.field_name)))}
              </Link>
              <StateBadge state={p.path === "eligibility" && p.row.result ? String(p.row.result) : p.row.state} />
              {work && p.open.includes(p.row.state ?? "") && can(p.path, "manage") && (
                <Button type="button" variant="outline" className="h-8 px-3 text-xs" disabled={busy !== ""} onClick={() => run(p)}>
                  {busy === p.row.id && <Loader2 className="size-3.5 animate-spin" />} {tr(p.button)}
                </Button>
              )}
            </div>
            {p.path === "renewal-diffs" && (
              <dl className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <div className="rounded-md bg-muted/50 px-2.5 py-2">
                  <dt className="text-xs text-muted-foreground khmer-safe">{tr("On the old letter")}</dt>
                  <dd className="break-words whitespace-pre-wrap khmer-safe">{String(p.row.prior_value || "—")}</dd>
                </div>
                <div className="rounded-md bg-accent px-2.5 py-2">
                  <dt className="text-xs text-muted-foreground khmer-safe">{tr("In the application")}</dt>
                  <dd className="break-words whitespace-pre-wrap khmer-safe">{String(p.row.proposed_value || "—")}</dd>
                </div>
              </dl>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

/** What usually comes next. The new form opens with this record filled in. */
const NEXT: Record<string, { path: string; field: string; label: string }[]> = {
  customers: [
    { path: "identities", field: "customer_id", label: "Identity number" },
    { path: "addresses", field: "customer_id", label: "Address" },
    { path: "aliases", field: "customer_id", label: "Other spelling" },
    { path: "companies", field: "customer_id", label: "Company" },
    { path: "applications", field: "customer_id", label: "Application" },
    { path: "duplicate-cases", field: "customer_id", label: "Duplicate case" },
  ],
  companies: [{ path: "stores", field: "company_id", label: "Store" }],
  stores: [
    { path: "site-addresses", field: "store_id", label: "Address lines" },
    { path: "site-checks", field: "store_id", label: "Inspection" },
    { path: "site-changes", field: "store_id", label: "Relocation" },
    { path: "applications", field: "store_id", label: "Application" },
  ],
  "operation-years": [
    { path: "requirements", field: "operation_year_id", label: "Checklist item" },
    { path: "number-series", field: "operation_year_id", label: "Number series" },
  ],
  applications: [
    { path: "renewals", field: "application_id", label: "Renewal" },
    { path: "case-policies", field: "application_id", label: "Case policy" },
    { path: "receipts", field: "application_id", label: "Receipt" },
  ],
  submissions: [{ path: "print-jobs", field: "submission_id", label: "Print the request form" }],
  templates: [{ path: "template-reviews", field: "template_id", label: "Proof" }],
  certificates: [{ path: "print-jobs", field: "certificate_id", label: "Print job" }],
  receipts: [{ path: "print-jobs", field: "receipt_id", label: "Print job" }],
  "print-jobs": [{ path: "reprints", field: "print_job_id", label: "Reprint" }],
  periods: [{ path: "report-runs", field: "period_id", label: "Report" }],
  "report-runs": [{ path: "exports", field: "report_run_id", label: "Export" }],
  assignments: [
    { path: "findings", field: "assignment_id", label: "Finding" },
    { path: "recommendations", field: "assignment_id", label: "Recommendation" },
  ],
  findings: [{ path: "corrections", field: "finding_id", label: "Correction" }],
  letters: [
    { path: "replacements", field: "letter_id", label: "Replacement" },
    { path: "voids", field: "letter_id", label: "Void" },
    { path: "certificates", field: "letter_id", label: "Certificate" },
  ],
};

/** Whether the server would take such a record now, so that no button leads to a refusal that is known beforehand. */
function fits(path: string, target: string, row: Row): boolean {
  if (target === "receipts") return !!row.submitted_at;
  if (path === "applications") return target === "renewals" ? row.request_kind === "RENEWAL" && !row.extra?.renewal && ["DRAFT", "RETURNED"].includes(row.state ?? "") : !row.extra?.has_policy;
  if (path === "assignments") return row.state === "CLAIMED" && !!row.extra?.is_mine && !(target === "recommendations" && row.extra?.recommendation);
  if (path === "findings") return row.state === "RAISED" && !((row.extra?.corrections ?? []) as Row[]).some((c) => c.state === "DRAFT");
  if (path === "letters") return row.state === "ISSUED";
  const needed: Record<string, string> = { submissions: "FROZEN", templates: "DRAFT", certificates: "RENDERED", receipts: "RECORDED", "print-jobs": "PRINTED", "report-runs": "FROZEN" };
  if (path in needed) return row.state === needed[path];
  return true;
}

function NextSteps({ path, row }: { path: string; row: Row }) {
  const { tr, can } = useAuth();
  const steps = NEXT[path].filter((s) => can(s.path, "create") && fits(path, s.path, row));
  if (steps.length === 0 || row.extra?.erased_at || row.extra?.continue_with) return null;
  return (
    <section className="space-y-2 border-t border-border pt-4">
      <h3 className="text-sm font-semibold khmer-safe">{tr("Add to this record")}</h3>
      <div className="flex flex-wrap gap-2">
        {steps.map((s) => (
          <Link key={s.path} href={`/${s.path}?create=1&${s.field}=${row.id}`} className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-border px-3 text-xs font-medium hover:bg-muted/60 khmer-safe">
            <Plus className="size-3.5" /> {tr(s.label)}
          </Link>
        ))}
      </div>
    </section>
  );
}

/** Parts of the detail panel that only one kind of record has. */
export function RecordExtras({ path, row, onChanged }: { path: string; row: Row; onChanged: () => void }) {
  if (path === "applications")
    return (
      <>
        <Checklist row={row} onChanged={onChanged} />
        <NextSteps path={path} row={row} />
      </>
    );
  if (path === "renewals") return <RenewalParts row={row} onChanged={onChanged} />;
  if (path === "evidence") return <OpenFile row={row} />;
  if (path in PAPERS)
    return (
      <>
        <Paper path={path} row={row} onChanged={onChanged} />
        {path in NEXT && <NextSteps path={path} row={row} />}
      </>
    );
  if (path in NEXT) return <NextSteps path={path} row={row} />;
  if (path === "template-reviews") return <ProofButton key={row.row_version} id={row.id} />;
  if (path === "policy-versions") return <PolicyChanges row={row} />;
  return null;
}
