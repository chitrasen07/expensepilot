import { type Expense } from "@/lib/types";

export function ExpenseFields({
  categories,
  expense,
}: {
  categories: string[];
  expense?: Expense;
}) {
  return (
    <>
      <label className="field">
        Merchant
        <input name="merchant" required maxLength={200} defaultValue={expense?.merchant} />
      </label>
      <div className="grid gap-4 sm:grid-cols-3">
        <label className="field">
          Amount
          <input name="amount" required inputMode="decimal" defaultValue={expense?.amount} placeholder="0.00" />
        </label>
        <label className="field">
          Currency
          <input name="currency" required maxLength={3} defaultValue={expense?.currency ?? "USD"} />
        </label>
        <label className="field">
          Date
          <input name="expense_date" type="date" required defaultValue={expense?.expense_date} />
        </label>
      </div>
      <label className="field">
        Category
        <select name="category" required defaultValue={expense?.category ?? ""}>
          <option value="" disabled>
            Select
          </option>
          {categories.map((category) => (
            <option key={category}>{category}</option>
          ))}
        </select>
      </label>
      <label className="field">
        Reference
        <input name="reference" maxLength={80} defaultValue={expense?.reference} />
      </label>
      <label className="field">
        Description
        <textarea name="description" maxLength={2000} defaultValue={expense?.description} />
      </label>
    </>
  );
}
