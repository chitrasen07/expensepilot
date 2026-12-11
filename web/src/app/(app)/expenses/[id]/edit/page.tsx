import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { ExpenseFields } from "@/components/expense-fields";
import { ExpenseForm } from "@/components/expense-form";
import { updateExpense } from "@/lib/actions";
import { ApiError, api } from "@/lib/api";
import type { Expense } from "@/lib/types";

export default function EditExpensePage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <Suspense fallback={<p className="text-sm text-muted">Loading expense…</p>}>
      <EditExpense params={params} />
    </Suspense>
  );
}

async function EditExpense({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let expense: Expense;
  try {
    expense = await api<Expense>(`/api/expenses/${id}`);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }
  if (expense.status !== "pending") {
    return (
      <div className="grid gap-3">
        <h1 className="text-2xl font-medium">This expense is locked</h1>
        <p className="text-sm text-muted">Only pending expenses can be edited.</p>
        <Link href={`/expenses/${expense.id}`}>Back to expense</Link>
      </div>
    );
  }
  const categories = await api<{ categories: string[] }>("/api/categories");
  return (
    <div className="grid gap-6">
      <div>
        <Link href={`/expenses/${expense.id}`} className="text-sm text-muted">
          {expense.merchant}
        </Link>
        <h1 className="mt-2 text-2xl font-medium tracking-tight">Edit expense</h1>
      </div>
      <ExpenseForm action={updateExpense.bind(null, expense.id)} submit="Save changes">
        <ExpenseFields categories={categories.categories} expense={expense} />
      </ExpenseForm>
    </div>
  );
}
