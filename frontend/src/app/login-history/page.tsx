"use client";

import React from "react";
import { History } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { PagedLog } from "@/components/paged-log";
import { Badge, PageHeader } from "@/components/ui";
import { formatDateTime } from "@/lib/i18n";

interface Entry {
  id: string;
  username_attempted: string;
  ip_address: string | null;
  success: boolean;
  failure_reason: string | null;
  created_at: string;
}

export default function LoginHistoryPage() {
  const { tr, lang } = useAuth();
  return (
    <div className="space-y-5">
      <PageHeader title="Sign-in history" subtitle="Successful and refused sign-ins of this authority" icon={History} />
      <PagedLog<Entry>
        url="/login-history"
        columns={[
          { label: "Time", cell: (e) => <span className="whitespace-nowrap tabular-nums">{formatDateTime(e.created_at, lang)}</span> },
          { label: "Login name", cell: (e) => e.username_attempted },
          { label: "Result", cell: (e) => <Badge tone={e.success ? "emerald" : "rose"}>{e.success ? "Signed in" : "Refused"}</Badge> },
          { label: "Reason", cell: (e) => (e.failure_reason ? tr(e.failure_reason) : "—") },
          { label: "Address", cell: (e) => <span className="font-mono">{e.ip_address}</span> },
        ]}
      />
    </div>
  );
}
