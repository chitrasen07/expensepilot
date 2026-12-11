import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase";

export async function GET(request: Request) {
  const supabase = await createClient();
  const { data } = await supabase.auth.getUser();
  if (!data.user) return NextResponse.redirect(new URL("/login", request.url));
  const { data: sessionData } = await supabase.auth.getSession();
  const token = sessionData.session?.access_token;
  if (!token) return NextResponse.redirect(new URL("/login", request.url));

  const base = process.env.API_URL?.replace(/\/$/, "");
  if (!base) return NextResponse.json({ detail: "API_URL is not set" }, { status: 500 });
  const incoming = new URL(request.url);
  const upstream = await fetch(`${base}/api/expenses/export${incoming.search}`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (!upstream.ok) return new NextResponse(await upstream.text(), { status: upstream.status });
  return new NextResponse(upstream.body, {
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": 'attachment; filename="expenses.csv"',
    },
  });
}
