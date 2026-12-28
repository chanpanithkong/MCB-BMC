"use client";

import React, { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { Card, Input, Notice, PaginationBar } from "@/components/ui";
import { apiFetchPage } from "@/lib/api";

/** A read-only list that the server pages, for logs of any length. */
export function PagedLog<T extends { id: string }>({ url, search, columns }: { url: string; search?: string; columns: { label: string; cell: (row: T) => React.ReactNode }[] }) {
  const { tr } = useAuth();
  const [rows, setRows] = useState<T[] | null>(null);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(25);
  const [text, setText] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let current = true;
    const wait = setTimeout(() => {
      apiFetchPage<T>(`${url}?${new URLSearchParams({ page: String(page), page_size: String(size), ...(text.trim() ? { q: text.trim() } : {}) })}`)
        .then((d) => current && (setRows(d.data), setTotal(d.meta.total), setError("")))
        .catch((e) => current && (setRows([]), setError(e.message)));
    }, text ? 300 : 0);
    return () => {
      current = false;
      clearTimeout(wait);
    };
  }, [url, page, size, text]);

  return (
    <Card className="p-4">
      {search && (
        <div className="relative mb-3 max-w-md">
          <Search className="pointer-events-none absolute top-1/2 start-3 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input aria-label={tr("Search")} className="ps-9" placeholder={search} value={text} onChange={(e) => { setText(e.target.value); setPage(1); }} />
        </div>
      )}
      {error && <Notice tone="danger">{error}</Notice>}
      <div className="scrollbar-thin overflow-x-auto">
        <table className="w-full text-start text-sm">
          <thead><tr className="border-b border-border text-xs font-semibold text-muted-foreground">{columns.map((c) => <th key={c.label} className="px-2 py-3 khmer-safe">{tr(c.label)}</th>)}</tr></thead>
          <tbody className="divide-y divide-border">{rows?.map((r) => <tr key={r.id} className="align-top">{columns.map((c) => <td key={c.label} className="px-2 py-2 text-xs">{c.cell(r)}</td>)}</tr>)}</tbody>
        </table>
      </div>
      {!error && rows?.length === 0 && <p className="py-8 text-center text-sm text-muted-foreground khmer-safe">{tr("No records found")}</p>}
      <PaginationBar page={page} pageSize={size} totalItems={total} totalPages={Math.max(1, Math.ceil(total / size))} onPageChange={setPage} onPageSizeChange={(s) => { setSize(s); setPage(1); }} />
    </Card>
  );
}
