import Link from "next/link";
import { Suspense } from "react";
import { Nav } from "@/components/nav";
import { ThemeToggle } from "@/components/theme-toggle";
import { signOut } from "@/lib/actions";
import { createClient } from "@/lib/supabase";
import { redirect } from "next/navigation";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="mx-auto grid min-h-screen max-w-6xl md:grid-cols-[220px_1fr]">
      <Suspense fallback={<aside className="border-line bg-sidebar md:border-r" />}>
        <Rail />
      </Suspense>
      <div className="px-5 py-6 md:px-8">{children}</div>
    </div>
  );
}

async function Rail() {
  const supabase = await createClient();
  const { data } = await supabase.auth.getUser();
  if (!data.user) redirect("/login");
  return (
    <aside className="flex items-center justify-between gap-4 border-b border-line bg-sidebar px-4 py-3 md:sticky md:top-0 md:h-screen md:flex-col md:items-stretch md:justify-between md:border-r md:border-b-0 md:py-6">
      <div className="grid gap-4">
        <Link href="/expenses" className="px-2 font-medium">
          ExpensePilot
        </Link>
        <Nav />
      </div>
      <div className="grid gap-3">
        <p className="max-w-40 truncate px-2 text-xs text-muted">{data.user.email}</p>
        <ThemeToggle />
        <form action={signOut}>
          <button className="btn-secondary w-full" type="submit">
            Sign out
          </button>
        </form>
      </div>
    </aside>
  );
}
