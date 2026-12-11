export type Expense = {
  id: string;
  merchant: string;
  amount: string;
  currency: string;
  category: string;
  expense_date: string;
  description: string;
  reference: string;
  status: "pending" | "approved" | "rejected";
  review_note: string | null;
  created_at: string;
};

export type ExpensePage = {
  items: Expense[];
  total: number;
  limit: number;
  offset: number;
};

export type Summary = {
  totals: { currency: string; status: string; total: string; count: number }[];
  by_category: { category: string; currency: string; total: string; count: number }[];
  by_month: { month: string; currency: string; total: string; count: number }[];
};

export type McpToken = {
  id: string;
  label: string;
  created_at: string;
  revoked_at: string | null;
};

export type ActionState = { error?: string; message?: string; token?: string };
