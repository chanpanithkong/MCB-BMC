"use client";

import React, { useEffect, useState } from "react";
import { FileBarChart, FileSpreadsheet, FileText, Play, Table2 } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { AnyValue } from "@/components/resource/facts";
import { Button, Card, Field, Input, Notice, PageHeader, PaginationBar, Section, Select, usePagination } from "@/components/ui";
import { apiFetch, downloadFile } from "@/lib/api";

interface Report {
  code: string;
  title: string;
  note: string;
  columns: string[];
  districts?: { id: string; code: string; name_kh: string; name_en: string }[];
}

interface Answer extends Report {
  rows: unknown[][];
  total: number;
  date_from: string;
  date_to: string;
}

export default function ReportsPage() {
  const { tr, user, lang } = useAuth();
  const [list, setList] = useState<Report[] | null>(null);
  const [code, setCode] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [district, setDistrict] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const pager = usePagination(answer?.rows ?? [], 25);

  useEffect(() => {
    apiFetch<Report[]>("/reports").then((r) => { setList(r); setCode(r[0]?.code ?? ""); }).catch((e) => setError(e.message));
  }, []);

  const query = (format: string) => `/reports/${code}?${new URLSearchParams({ format, ...(from ? { date_from: from } : {}), ...(to ? { date_to: to } : {}), ...(chosen?.districts && district ? { district_id: district } : {}) })}`;
  const doing = async (work: () => Promise<void>) => {
    setBusy(true);
    setError("");
    try {
      await work();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const chosen = list?.find((r) => r.code === code);

  return (
    <div className="space-y-5">
      <PageHeader title="Reports" subtitle="Lists for control and audit, on screen or as a file" icon={FileBarChart} />
      {list?.length === 0 && <Notice>{tr("No report of this phase belongs to your role.")}</Notice>}
      {error && <Notice tone="danger">{error}</Notice>}
      {chosen && (
        <Card className="space-y-4 p-5">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-[2fr_1fr_1fr]">
            <Field label="Report" htmlFor="report">
              <Select id="report" aria-label={tr("Report")} value={code} onChange={(e) => { setCode(e.target.value); setAnswer(null); }}>
                {list?.map((r) => <option key={r.code} value={r.code}>{`${r.code} · ${tr(r.title)}`}</option>)}
              </Select>
            </Field>
            <Field label="From" htmlFor="from"><Input id="from" type="date" max={to || user?.today} value={from} onChange={(e) => setFrom(e.target.value)} /></Field>
            <Field label="To" htmlFor="to"><Input id="to" type="date" min={from} value={to} onChange={(e) => setTo(e.target.value)} /></Field>
          </div>
          {chosen.districts && (
            <Field label="District" htmlFor="district">
              <Select id="district" value={district} onChange={(e) => { setDistrict(e.target.value); setAnswer(null); }}>
                <option value="">{tr("All districts")}</option>
                {chosen.districts.map((d) => <option key={d.id} value={d.id}>{`${d.code} · ${lang === "km" ? d.name_kh : d.name_en}`}</option>)}
              </Select>
            </Field>
          )}
          <p className="text-xs text-muted-foreground khmer-safe">{chosen.note && `${tr(chosen.note)} `}{tr("Without days the report covers the last 365 days.")}</p>
          <div className="flex flex-wrap gap-2">
            <Button disabled={busy} onClick={() => doing(async () => { setAnswer(await apiFetch<Answer>(query("json"))); pager.setPage(1); })}><Play className="size-4" /> {tr("Show")}</Button>
            {([["pdf", "PDF", FileText], ["xlsx", "Excel", FileSpreadsheet], ["csv", "CSV", Table2]] as const).map(([format, name, Icon]) => (
              <Button key={format} variant="outline" disabled={busy} onClick={() => doing(() => downloadFile(query(format), `${code}.${format}`))}><Icon className="size-4" /> {name}</Button>
            ))}
          </div>
        </Card>
      )}
      {answer && (
        <Section title={`${answer.code} · ${tr(answer.title)}`} description={`${answer.date_from} – ${answer.date_to}`}>
          {answer.total > answer.rows.length && <Notice className="mb-3">{tr("The first {n} of {total} lines. The files hold all of them.", { n: answer.rows.length, total: answer.total })}</Notice>}
          {answer.rows.length === 0 ? (
            <p className="py-8 text-center text-sm text-muted-foreground khmer-safe">{tr("Nothing in this period.")}</p>
          ) : (
            <>
              <div className="scrollbar-thin overflow-x-auto">
                <table className="w-full text-start text-xs">
                  <thead><tr className="border-b border-border text-muted-foreground">{answer.columns.map((c) => <th key={c} className="px-2 py-2.5 font-semibold khmer-safe">{tr(c)}</th>)}</tr></thead>
                  <tbody className="divide-y divide-border">
                    {pager.pagedItems.map((r, i) => <tr key={i} className="align-top">{r.map((v, n) => <td key={n} className="px-2 py-2"><AnyValue value={v} /></td>)}</tr>)}
                  </tbody>
                </table>
              </div>
              <PaginationBar page={pager.page} totalPages={pager.totalPages} totalItems={pager.totalItems} pageSize={pager.pageSize} onPageChange={pager.setPage} onPageSizeChange={pager.setPageSize} />
            </>
          )}
        </Section>
      )}
    </div>
  );
}
