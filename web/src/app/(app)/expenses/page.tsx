import Link from "next/link";
import { Suspense } from "react";
import { StatusText } from "@/components/status-text";
import { api } from "@/lib/api";
import { first, formatDate, formatMoney, queryString } from "@/lib/format";
import type { ExpensePage, Summary } from "@/lib/types";

const PAGE_SIZE = 25;

export default function ExpensesPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  return (
    <Suspense fallback={<p className="text-sm text-muted">Loading expenses…</p>}>
      <Expenses searchParams={searchParams} />
    </Suspense>
  );
}

async function Expenses({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const filters = {
    q: first(params.q),
    status: first(params.status),
    category: first(params.category),
    date_from: first(params.date_from),
    date_to: first(params.date_to),
  };
  const page = Math.max(1, Number(first(params.page)) || 1);
  const [categories, list, summary] = await Promise.all([
    api<{ categories: string[] }>("/api/categories"),
    api<ExpensePage>(
      `/api/expenses${queryString({ ...filters, limit: String(PAGE_SIZE), offset: String((page - 1) * PAGE_SIZE) })}`,
    ),
    api<Summary>(`/api/expenses/summary${queryString(filters)}`),
  ]);
  const pages = Math.max(1, Math.ceil(list.total / PAGE_SIZE));
  const currencies = [...new Set(summary.totals.map((row) => row.currency))];

  return (
    <div className="grid gap-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-medium tracking-tight">Expenses</h1>
        <Link href="/expenses/new" className="btn">
          New expense
        </Link>
      </div>
      {currencies.length === 0 ? (
        <p className="text-sm text-muted">No expenses in this view.</p>
      ) : (
        <div className="grid gap-1 text-sm">
          {currencies.map((currency) => (
            <p key={currency}>
              <span className="text-muted">{currency}</span>
              {["approved", "pending", "rejected"].map((status) => {
                const row = summary.totals.find((item) => item.currency === currency && item.status === status);
                return (
                  <span key={status}>
                    {" "}
                    · <span className="capitalize">{status}</span> {formatMoney(row?.total ?? "0.00", currency)}
                  </span>
                );
              })}
            </p>
          ))}
        </div>
      )}
      <form className="flex flex-wrap items-end gap-3" action="/expenses">
        <label className="field min-w-40 flex-1">
          Search
          <input name="q" defaultValue={filters.q} />
        </label>
        <label className="field">
          Status
          <select name="status" defaultValue={filters.status}>
            <option value="">All</option>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
          </select>
        </label>
        <label className="field">
          Category
          <select name="category" defaultValue={filters.category}>
            <option value="">All</option>
            {categories.categories.map((category) => (
              <option key={category}>{category}</option>
            ))}
          </select>
        </label>
        <label className="field">
          From
          <input name="date_from" type="date" defaultValue={filters.date_from} />
        </label>
        <label className="field">
          To
          <input name="date_to" type="date" defaultValue={filters.date_to} />
        </label>
        <button className="btn-secondary" type="submit">
          Apply
        </button>
      </form>
      <table className="data-table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Merchant</th>
            <th>Category</th>
            <th>Status</th>
            <th className="num">Amount</th>
          </tr>
        </thead>
        <tbody>
          {list.items.map((expense) => (
            <tr key={expense.id}>
              <td>{formatDate(expense.expense_date)}</td>
              <td>
                <Link href={`/expenses/${expense.id}`}>{expense.merchant}</Link>
              </td>
              <td>{expense.category}</td>
              <td>
                <StatusText status={expense.status} />
              </td>
              <td className="num">{formatMoney(expense.amount, expense.currency)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {list.total === 0 ? <p className="text-sm text-muted">No expenses match these filters.</p> : null}
      <div className="flex items-center justify-between text-sm">
        <p className="text-muted">
          Page {Math.min(page, pages)} of {pages}
        </p>
        <div className="flex gap-3">
          {page > 1 ? <Link href={`/expenses${queryString({ ...filters, page: String(page - 1) })}`}>Previous</Link> : null}
          {page < pages ? <Link href={`/expenses${queryString({ ...filters, page: String(page + 1) })}`}>Next</Link> : null}
        </div>
      </div>
    </div>
  );
}
