import Link from "next/link";
import { ThemeToggle } from "@/components/theme-toggle";

const preview = [
  ["2 Dec 2026", "Northwind", "Software", "Pending", "$420.00"],
  ["28 Nov 2026", "Alpine Rail", "Travel", "Approved", "$86.40"],
  ["12 Nov 2026", "Harbor Lunch", "Meals", "Rejected", "$64.00"],
];

export default function Home() {
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-6 py-4">
        <Link href="/" className="font-medium">
          ExpensePilot
        </Link>
        <div className="flex items-center gap-2">
          <ThemeToggle />
          <Link href="/login" className="btn-secondary">
            Sign in
          </Link>
          <Link href="/register" className="btn">
            Create account
          </Link>
        </div>
      </header>
      <main className="mx-auto grid max-w-5xl gap-14 px-6 pt-14 pb-20">
        <section className="max-w-2xl">
          <h1 className="text-[2rem] leading-tight font-medium tracking-tight">
            Expenses, reviewed before they are final.
          </h1>
          <p className="mt-4 text-base leading-7 text-muted">
            ExpensePilot stores the ledger, and a person approves or rejects each expense. Claude can file a
            receipt through a remote MCP connection. This application does not call an AI API and does not hold
            an AI key.
          </p>
          <div className="mt-6 flex gap-2">
            <Link href="/register" className="btn">
              Create account
            </Link>
            <Link href="/login" className="btn-secondary">
              Sign in
            </Link>
          </div>
        </section>
        <section className="grid gap-8 md:grid-cols-3">
          <div>
            <h2 className="font-medium">File</h2>
            <p className="mt-2 text-sm leading-6 text-muted">
              Enter an expense, or ask Claude to create one from a receipt it has read.
            </p>
          </div>
          <div>
            <h2 className="font-medium">Review</h2>
            <p className="mt-2 text-sm leading-6 text-muted">
              New rows stay pending. Approving or rejecting is a separate action in ExpensePilot.
            </p>
          </div>
          <div>
            <h2 className="font-medium">Report</h2>
            <p className="mt-2 text-sm leading-6 text-muted">
              Totals come from stored rows. Export the same filtered rows as CSV.
            </p>
          </div>
        </section>
        <section>
          <table className="data-table">
            <caption className="mb-3 text-left text-sm text-muted">
              Preview of the expenses table. These rows are not stored data.
            </caption>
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
              {preview.map((row) => (
                <tr key={row[1]}>
                  {row.map((cell, index) => (
                    <td key={cell} className={index === 4 ? "num" : undefined}>
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </main>
    </div>
  );
}
