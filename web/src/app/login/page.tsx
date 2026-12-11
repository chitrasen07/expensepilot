import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { AuthForm } from "@/components/auth-form";
import { AuthFields, AuthShell } from "@/components/auth-shell";
import { SetupNotice } from "@/components/setup-notice";
import { login } from "@/lib/actions";
import { envReady } from "@/lib/env";
import { first } from "@/lib/format";

export default function LoginPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  return (
    <AuthShell title="Sign in">
      <Suspense fallback={<p className="text-sm text-muted">Loading…</p>}>
        <LoginForm searchParams={searchParams} />
      </Suspense>
    </AuthShell>
  );
}

async function LoginForm({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  await connection();
  if (!envReady()) return <SetupNotice />;
  const params = await searchParams;
  return (
    <AuthForm action={login} submit="Sign in" next={first(params.next) || "/expenses"}>
      <AuthFields passwordAutoComplete="current-password" />
      <p className="text-sm text-muted">
        No account yet? <Link href="/register">Create one</Link>
      </p>
    </AuthForm>
  );
}
