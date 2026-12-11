import Link from "next/link";
import { Suspense } from "react";
import { SpendChart } from "@/components/spend-chart";
import { api } from "@/lib/api";
import { first, formatMoney, queryString } from "@/lib/format";
import type { Summary } from "@/lib/types";

export default function ReportsPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  return (
    <Suspense fallback={<p className="text-sm text-muted">Loading reports…</p>}>
      <Reports searchParams={searchParams} />
    </Suspense>
  );
}

async function Reports({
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
  const summary = await api<Summary>(`/api/expenses/summary${queryString(filters)}`);
  const currencies = [
    ...new Set([...summary.totals, ...summary.by_month].map((row) => row.currency)),
  ];
  const currency = first(params.currency) || currencies[0] || "";
  const months = summary.by_month.filter((row) => row.currency === currency);
  const categories = summary.by_category.filter((row) => row.currency === currency);

  return (
    <div className="grid gap-8">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-medium tracking-tight">Reports</h1>
        <a className="btn-secondary" href={`/reports/export${queryString(filters)}`}>
          Export CSV
        </a>
      </div>
      <form className="flex flex-wrap items-end gap-3" action="/reports">
        <label className="field">
          From
          <input name="date_from" type="date" defaultValue={filters.date_from} />
        </label>
        <label className="field">
          To
          <input name="date_to" type="date" defaultValue={filters.date_to} />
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
        <button className="btn-secondary" type="submit">
          Apply
        </button>
      </form>
      {currencies.length > 1 ? (
        <div className="flex gap-3 text-sm">
          {currencies.map((item) => (
            <Link
              key={item}
              href={`/reports${queryString({ ...filters, currency: item })}`}
              aria-current={item === currency ? "page" : undefined}
            >
              {item}
            </Link>
          ))}
        </div>
      ) : null}
      <section className="grid gap-2">
        <h2 className="font-medium">Totals {currency}</h2>
        {currency ? (
          <p className="text-sm">
            {["approved", "pending", "rejected"].map((status, index) => {
              const row = summary.totals.find((item) => item.currency === currency && item.status === status);
              return (
                <span key={status}>
                  {index > 0 ? " · " : ""}
                  <span className="capitalize">{status}</span> {formatMoney(row?.total ?? "0.00", currency)}
                </span>
              );
            })}
          </p>
        ) : (
          <p className="text-sm text-muted">No expenses in this view.</p>
        )}
      </section>
      <section className="grid gap-3">
        <h2 className="font-medium">Approved spend by month</h2>
        <p className="text-sm text-muted">Category and month figures count approved expenses only.</p>
        {months.length > 0 ? (
          <SpendChart data={months.map((row) => ({ month: row.month, total: Number(row.total) }))} />
        ) : (
          <p className="text-sm text-muted">No approved expenses in this view.</p>
        )}
      </section>
      <section>
        <h2 className="mb-2 font-medium">Approved by category</h2>
        <table className="data-table">
          <thead>
            <tr>
              <th>Category</th>
              <th className="num">Count</th>
              <th className="num">Total</th>
            </tr>
          </thead>
          <tbody>
            {categories.map((row) => (
              <tr key={row.category}>
                <td>{row.category}</td>
                <td className="num">{row.count}</td>
                <td className="num">{formatMoney(row.total, row.currency)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
