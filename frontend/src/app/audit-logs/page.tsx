"use client";

import React, { useState } from "react";
import { ScrollText } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { PagedLog } from "@/components/paged-log";
import { AnyValue, nameOf } from "@/components/resource/facts";
import { Badge, PageHeader } from "@/components/ui";
import { formatDateTime } from "@/lib/i18n";

interface Log {
  id: string;
  role_code: string | null;
  client_ip: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  old_values: Record<string, unknown> | null;
  new_values: Record<string, unknown> | null;
  created_at: string;
}

function Changes({ log }: { log: Log }) {
  const { tr } = useAuth();
  const names = [...new Set([...Object.keys(log.old_values ?? {}), ...Object.keys(log.new_values ?? {})])];
  const [open, setOpen] = useState(false);
  if (names.length === 0) return <span className="text-muted-foreground">—</span>;
  return (
    <details className="max-w-md" onToggle={(e) => setOpen(e.currentTarget.open)}>
      <summary className="cursor-pointer font-medium text-primary khmer-safe">{tr("{n} values", { n: names.length })}</summary>
      {open && <dl className="mt-1.5 space-y-1.5">
        {names.map((n) => (
          <div key={n}>
            <dt className="text-muted-foreground khmer-safe">{tr(nameOf(n))}</dt>
            <dd className="break-words">
              {log.old_values && n in log.old_values && <><s className="text-muted-foreground"><AnyValue value={log.old_values[n]} /></s>{" → "}</>}
              <AnyValue value={log.new_values?.[n]} />
            </dd>
          </div>
        ))}
      </dl>}
    </details>
  );
}

export default function AuditLogsPage() {
  const { tr, lang } = useAuth();
  return (
    <div className="space-y-5">
      <PageHeader title="Change log" subtitle="Every change with the values before and after it. Personal values are masked." icon={ScrollText} />
      <PagedLog<Log>
        url="/audit-logs"
        search="Search by step, kind of record or reference..."
        columns={[
          { label: "Time", cell: (l) => <span className="whitespace-nowrap tabular-nums">{formatDateTime(l.created_at, lang)}</span> },
          { label: "Step", cell: (l) => <Badge tone="indigo">{l.action.replaceAll("_", " ")}</Badge> },
          { label: "Record", cell: (l) => <>{tr(nameOf(l.entity_type))} <span className="font-mono text-muted-foreground">{l.entity_id?.slice(0, 8)}</span></> },
          { label: "Role", cell: (l) => <span className="break-words">{l.role_code?.replaceAll("_", " ")}</span> },
          { label: "Values", cell: (l) => <Changes log={l} /> },
          { label: "Address", cell: (l) => <span className="font-mono">{l.client_ip}</span> },
        ]}
      />
    </div>
  );
}
