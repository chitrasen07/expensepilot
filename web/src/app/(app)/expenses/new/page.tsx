import Link from "next/link";
import { Suspense } from "react";
import { ExpenseFields } from "@/components/expense-fields";
import { ExpenseForm } from "@/components/expense-form";
import { createExpense } from "@/lib/actions";
import { api } from "@/lib/api";

export default function NewExpensePage() {
  return (
    <Suspense fallback={<p className="text-sm text-muted">Loading…</p>}>
      <NewExpense />
    </Suspense>
  );
}

async function NewExpense() {
  const categories = await api<{ categories: string[] }>("/api/categories");
  return (
    <div className="grid gap-6">
      <div>
        <Link href="/expenses" className="text-sm text-muted">
          Expenses
        </Link>
        <h1 className="mt-2 text-2xl font-medium tracking-tight">New expense</h1>
      </div>
      <ExpenseForm action={createExpense} submit="Save expense">
        <ExpenseFields categories={categories.categories} />
      </ExpenseForm>
    </div>
  );
}
