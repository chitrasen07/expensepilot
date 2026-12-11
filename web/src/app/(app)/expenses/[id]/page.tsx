import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { ConfirmSubmit } from "@/components/confirm-submit";
import { StatusText } from "@/components/status-text";
import { approveExpense, deleteExpense, rejectExpense } from "@/lib/actions";
import { ApiError, api } from "@/lib/api";
import { formatDate, formatMoney } from "@/lib/format";
import type { Expense } from "@/lib/types";

export default function ExpensePage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <Suspense fallback={<p className="text-sm text-muted">Loading expense…</p>}>
      <ExpenseDetail params={params} />
    </Suspense>
  );
}

async function ExpenseDetail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let expense: Expense;
  try {
    expense = await api<Expense>(`/api/expenses/${id}`);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }
  const pending = expense.status === "pending";
  return (
    <div className="grid max-w-2xl gap-8">
      <div>
        <Link href="/expenses" className="text-sm text-muted">
          Expenses
        </Link>
        <div className="mt-2 flex items-baseline justify-between gap-4">
          <h1 className="text-2xl font-medium tracking-tight">{expense.merchant}</h1>
          <p className="text-xl tabular-nums">{formatMoney(expense.amount, expense.currency)}</p>
        </div>
        <p className="mt-2 text-sm">
          <StatusText status={expense.status} />
        </p>
      </div>
      <dl className="grid grid-cols-[140px_1fr] gap-y-3 text-sm">
        <dt className="text-muted">Date</dt>
        <dd>{formatDate(expense.expense_date)}</dd>
        <dt className="text-muted">Category</dt>
        <dd>{expense.category}</dd>
        <dt className="text-muted">Reference</dt>
        <dd>{expense.reference || "—"}</dd>
        <dt className="text-muted">Description</dt>
        <dd className="whitespace-pre-wrap">{expense.description || "—"}</dd>
        <dt className="text-muted">Review note</dt>
        <dd>{expense.review_note || "—"}</dd>
      </dl>
      {pending ? (
        <div className="flex flex-wrap items-end gap-6">
          <form action={approveExpense.bind(null, expense.id)}>
            <button className="btn" type="submit">
              Approve
            </button>
          </form>
          <form action={rejectExpense.bind(null, expense.id)} className="grid gap-2">
            <label className="field">
              Review note
              <input name="note" maxLength={500} />
            </label>
            <button className="btn-quiet" type="submit">
              Reject
            </button>
          </form>
          <Link href={`/expenses/${expense.id}/edit`} className="btn-secondary">
            Edit
          </Link>
          <ConfirmSubmit
            action={deleteExpense.bind(null, expense.id)}
            label="Delete"
            message="Delete this pending expense?"
          />
        </div>
      ) : (
        <p className="text-sm text-muted">Reviewed expenses are locked.</p>
      )}
    </div>
  );
}
