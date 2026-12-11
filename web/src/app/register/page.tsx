import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { AuthForm } from "@/components/auth-form";
import { AuthFields, AuthShell } from "@/components/auth-shell";
import { SetupNotice } from "@/components/setup-notice";
import { register } from "@/lib/actions";
import { envReady } from "@/lib/env";

export default function RegisterPage() {
  return (
    <AuthShell title="Create account">
      <Suspense fallback={<p className="text-sm text-muted">Loading…</p>}>
        <RegisterForm />
      </Suspense>
    </AuthShell>
  );
}

async function RegisterForm() {
  await connection();
  if (!envReady()) return <SetupNotice />;
  return (
    <AuthForm action={register} submit="Create account">
      <AuthFields passwordAutoComplete="new-password" />
      <p className="text-sm text-muted">
        Already registered? <Link href="/login">Sign in</Link>
      </p>
    </AuthForm>
  );
}
