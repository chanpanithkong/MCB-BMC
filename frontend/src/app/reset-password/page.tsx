"use client";

import Link from "next/link";
import { ArrowLeft, KeyRound } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { Card } from "@/components/ui";

/** No code is sent or shown here: whoever knows a user name could otherwise take over the account. */
export default function ResetPasswordPage() {
  const { tr } = useAuth();
  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-6">
      <Card className="w-full max-w-md space-y-5 p-6">
        <div className="flex items-center gap-2.5">
          <div className="grid size-9 place-items-center rounded-lg bg-primary/10 text-primary">
            <KeyRound className="size-4" />
          </div>
          <h1 className="text-lg font-semibold khmer-safe">{tr("Forgot password?")}</h1>
        </div>
        <ol className="list-decimal space-y-2 ps-5 text-sm khmer-safe">
          <li>{tr("Ask your administrator for a temporary password.")}</li>
          <li>{tr("Sign in with it.")}</li>
          <li>{tr("Choose your own password when the system asks.")}</li>
        </ol>
        <Link href="/login" className="inline-flex items-center gap-1.5 border-t border-border pt-4 text-sm text-primary hover:underline khmer-safe">
          <ArrowLeft className="size-4" /> {tr("Back to Sign In")}
        </Link>
      </Card>
    </div>
  );
}
