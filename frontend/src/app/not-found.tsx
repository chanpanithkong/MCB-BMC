"use client";

import Link from "next/link";
import { useAuth } from "@/components/auth-provider";
import { Card } from "@/components/ui";

export default function NotFound() {
  const { tr } = useAuth();
  return (
    <Card className="mx-auto mt-16 max-w-md space-y-3 p-6 text-center">
      <h1 className="text-lg font-semibold khmer-safe">{tr("This page does not exist")}</h1>
      <p className="text-sm text-muted-foreground khmer-safe">{tr("The address may be wrong, or the page belongs to a later phase.")}</p>
      <Link href="/" className="inline-block text-sm font-medium text-primary hover:underline khmer-safe">{tr("Back to the dashboard")}</Link>
    </Card>
  );
}
