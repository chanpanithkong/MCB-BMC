"use client";

import React, { useRef, useState } from "react";
import { Check, Copy, Loader2, Save } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { Facts, FieldValue, nameOf } from "@/components/resource/facts";
import { type Draft, emptyDraft, FormFields, payloadOf } from "@/components/resource/form";
import { Button, Modal, Notice } from "@/components/ui";
import { ApiError, apiChange, apiFetch, newKey } from "@/lib/api";
import { shownLabel, type ActionDef, RESOURCES, type Row } from "@/lib/resources";

/** The same content keeps its key when it is sent again, so a lost answer never makes a second record. */
function useKey() {
  const last = useRef({ body: "", key: "" });
  return (body: unknown) => {
    const text = JSON.stringify(body);
    if (last.current.body !== text) last.current = { body: text, key: newKey() };
    return last.current.key;
  };
}

const asError = (e: unknown) => (e instanceof ApiError ? e : new ApiError(0, "ERR", e instanceof Error ? e.message : String(e)));

export function RecordDialog({ path, row, preset, onClose, onSaved }: { path: string; row: Row | null; preset?: Record<string, string>; onClose: () => void; onSaved: (row: Row) => void }) {
  const { tr } = useAuth();
  const def = RESOURCES[path];
  const fields = def.fields.filter((f) => f.write && (!row || f.edit));
  const [start, setStart] = useState<{ row: Row | null; draft: Draft }>({ row, draft: { ...emptyDraft(fields, row), ...(row ? {} : preset) } });
  const [draft, setDraft] = useState<Draft>(start.draft);
  const [latest, setLatest] = useState<Row | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const keyFor = useKey();

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    const body = payloadOf(fields, draft, row ? start.draft : undefined);
    if (row && Object.keys(body).length === 0) return onClose();
    setBusy(true);
    setError(null);
    try {
      const sent = start.row ? { ...body, row_version: start.row.row_version } : body;
      onSaved(await apiChange<Row>(row ? "PATCH" : "POST", row ? `/${path}/${row.id}` : `/${path}`, sent, keyFor(sent)));
    } catch (err) {
      const problem = asError(err);
      setError(problem);
      // What was typed stays; the newer version of the record is shown beside it.
      if (problem.code === "STALE_VERSION" && row) setLatest(await apiFetch<Row>(`/${path}/${row.id}`).catch(() => null));
    } finally {
      setBusy(false);
    }
  };

  const newest = latest ? emptyDraft(fields, latest) : null;
  const mine = fields.filter((f) => JSON.stringify(draft[f.name]) !== JSON.stringify(start.draft[f.name]));
  const theirs = newest ? fields.filter((f) => JSON.stringify(newest[f.name]) !== JSON.stringify(start.draft[f.name])) : [];
  const goOn = () => {
    if (!latest || !newest) return;
    setStart({ row: latest, draft: newest });
    setDraft({ ...newest, ...Object.fromEntries(mine.map((f) => [f.name, draft[f.name]])) });
    setLatest(null);
    setError(null);
  };

  return (
    <Modal open onClose={onClose} title={row ? `${tr("Edit")}: ${shownLabel(row.label)}` : `${tr("New")}: ${tr(def.title)}`}>
      <form onSubmit={save} className="space-y-5" noValidate={false}>
        {error && <Notice tone="danger">{error.message}</Notice>}
        {latest && (
          <Notice tone="warning" className="space-y-2">
            <p className="font-medium">{tr("Changed by somebody else in the meantime")}</p>
            {theirs.length === 0 && <p>{tr("None of the entries of this form.")}</p>}
            <ul className="space-y-1">
              {theirs.map((f) => (
                <li key={f.name}>
                  {tr(f.label)}: <b><FieldValue field={f} row={latest} full /></b>
                  {mine.includes(f) && <span> · {tr("your entry is kept in the form")}</span>}
                </li>
              ))}
            </ul>
            <Button type="button" size="sm" variant="outline" onClick={goOn}>{tr("Go on with my entries")}</Button>
          </Notice>
        )}
        <FormFields fields={fields} draft={draft} row={start.row} error={error} onChange={setDraft} prefix="record" />
        <div className="flex justify-end gap-2 border-t border-border pt-4">
          <Button type="button" variant="outline" onClick={onClose}>{tr("Cancel")}</Button>
          <Button type="submit" disabled={busy || latest !== null}>
            {busy ? <Loader2 className="size-4 animate-spin" /> : <Save className="size-4" />} {tr("Save")}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

/** A password or a link that the server never shows again. */
function OnceOnly({ name, value }: { name: string; value: string }) {
  const { tr } = useAuth();
  const [copied, setCopied] = useState(false);
  const text = name === "collect_token" ? `${window.location.origin}/collect#${value}` : value;
  return (
    <div className="rounded-lg border border-warning/30 bg-warning-soft p-3.5">
      <p className="text-sm font-medium text-warning khmer-safe">{tr(name === "collect_token" ? "Link for the recipient" : nameOf(name))}</p>
      <div className="mt-2 flex items-center gap-2">
        <code className="min-w-0 flex-1 rounded-md border border-border bg-card px-3 py-2 text-sm break-all text-foreground select-all">{text}</code>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="h-9"
          aria-label={tr("Copy")}
          onClick={() => navigator.clipboard?.writeText(text).then(() => setCopied(true), () => undefined)}
        >
          {copied ? <Check className="size-4 text-success" /> : <Copy className="size-4" />}
        </Button>
      </div>
      <p className="mt-2 text-xs text-warning khmer-safe">{tr("Shown only now. Hand it over on a safe way; nobody can read it here later.")}</p>
    </div>
  );
}

export function ActionDialog({ path, row, action, onClose, onDone }: { path: string; row: Row; action: ActionDef; onClose: () => void; onDone: (row: Row) => void }) {
  const { tr } = useAuth();
  const [draft, setDraft] = useState<Draft>(() => emptyDraft(action.params));
  const [version, setVersion] = useState(row.row_version);
  const [error, setError] = useState<ApiError | null>(null);
  const [outcome, setOutcome] = useState<Row["outcome"] | null>(null);
  const [busy, setBusy] = useState(false);
  const keyFor = useKey();

  const run = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const body = { row_version: version, parameters: payloadOf(action.params, draft) };
    try {
      const done = await apiChange<Row>("POST", `/${path}/${row.id}/${action.name}`, body, keyFor(body));
      onDone(done);
      setOutcome(done.outcome ?? {});
    } catch (err) {
      const problem = asError(err);
      setError(problem);
      if (problem.code === "STALE_VERSION") {
        const latest = await apiFetch<Row>(`/${path}/${row.id}`).catch(() => null);
        if (latest) {
          setVersion(latest.row_version);
          onDone(latest);
        }
      } else if (problem.details && typeof problem.details === "object") onDone(await apiFetch<Row>(`/${path}/${row.id}`).catch(() => row));
    } finally {
      setBusy(false);
    }
  };

  if (outcome) {
    const { private: secrets, ...facts } = outcome;
    return (
      <Modal open onClose={onClose} title={`${tr(action.label)}: ${shownLabel(row.label)}`} maxWidth="max-w-xl">
        <div className="space-y-4">
          <Notice tone="success">{tr("Done")}</Notice>
          {Object.entries(secrets ?? {}).map(([k, v]) => <OnceOnly key={k} name={k} value={v} />)}
          {Object.keys(facts).length > 0 && <Facts data={facts} />}
          <div className="flex justify-end border-t border-border pt-4"><Button type="button" onClick={onClose}>{tr("Close")}</Button></div>
        </div>
      </Modal>
    );
  }
  const more = error?.details && !Array.isArray(error.details) && typeof error.details === "object" ? (error.details as Record<string, unknown>) : null;
  return (
    <Modal open onClose={onClose} title={`${tr(action.label)}: ${shownLabel(row.label)}`} maxWidth="max-w-xl">
      <form onSubmit={run} className="space-y-4">
        {error && (
          <Notice tone="danger" className="space-y-2">
            <p>{error.message}</p>
            {more && error.code !== "STALE_VERSION" && <Facts data={more} />}
          </Notice>
        )}
        {error?.code === "STALE_VERSION" && <Notice tone="warning">{tr("The panel shows the latest version now. Read it, then press the button again.")}</Notice>}
        {action.help && <p className="text-sm text-muted-foreground khmer-safe">{tr(action.help)}</p>}
        <FormFields fields={action.params} draft={draft} error={error} onChange={setDraft} prefix="action" />
        <div className="flex justify-end gap-2 border-t border-border pt-4">
          <Button type="button" variant="outline" onClick={onClose}>{tr("Cancel")}</Button>
          <Button type="submit" autoFocus={action.params.length === 0} variant={DANGEROUS.has(`${path}/${action.name}`) ? "danger" : "primary"} disabled={busy}>
            {busy && <Loader2 className="size-4 animate-spin" />} {tr(action.label)}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

/** Steps that take something away from somebody or cannot be undone. */
const DANGEROUS = new Set(["site-changes/apply", "applications/take-back", "evidence/reject", "operation-years/close", "users/suspend", "grants/expire", "sessions/revoke", "jurisdictions/suspend", "disposals/confirm", "erasure-jobs/execute", "identity-providers/disconnect", "service-sites/promote-site"]);
