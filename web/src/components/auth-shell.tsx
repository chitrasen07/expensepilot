import Link from "next/link";

export function AuthShell({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <main className="mx-auto grid min-h-screen max-w-md content-center px-6 py-16">
      <Link href="/" className="mb-8 font-medium">
        ExpensePilot
      </Link>
      <h1 className="mb-6 text-2xl font-medium tracking-tight">{title}</h1>
      {children}
    </main>
  );
}

export function AuthFields({ passwordAutoComplete }: { passwordAutoComplete: "current-password" | "new-password" }) {
  return (
    <>
      <label className="field">
        Email
        <input name="email" type="email" autoComplete="email" required />
      </label>
      <label className="field">
        Password
        <input name="password" type="password" autoComplete={passwordAutoComplete} required minLength={8} />
      </label>
    </>
  );
}
