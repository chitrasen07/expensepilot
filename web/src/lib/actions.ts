"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { ApiError, api } from "@/lib/api";
import { createClient } from "@/lib/supabase";
import type { ActionState, Expense } from "@/lib/types";

function safeNext(value: FormDataEntryValue | null) {
  const next = String(value || "/expenses");
  if (!next.startsWith("/") || next.startsWith("//")) return "/expenses";
  return next;
}

function expenseBody(formData: FormData) {
  return {
    merchant: String(formData.get("merchant") || ""),
    amount: String(formData.get("amount") || ""),
    currency: String(formData.get("currency") || "USD"),
    category: String(formData.get("category") || ""),
    expense_date: String(formData.get("expense_date") || ""),
    description: String(formData.get("description") || ""),
    reference: String(formData.get("reference") || ""),
  };
}

export async function login(_state: ActionState, formData: FormData): Promise<ActionState> {
  const supabase = await createClient();
  const { error } = await supabase.auth.signInWithPassword({
    email: String(formData.get("email") || "").trim(),
    password: String(formData.get("password") || ""),
  });
  if (error) return { error: error.message };
  redirect(safeNext(formData.get("next")));
}

export async function register(_state: ActionState, formData: FormData): Promise<ActionState> {
  const supabase = await createClient();
  const { data, error } = await supabase.auth.signUp({
    email: String(formData.get("email") || "").trim(),
    password: String(formData.get("password") || ""),
  });
  if (error) return { error: error.message };
  if (!data.session) {
    return {
      message: "If this project requires email confirmation, use the link in that message, then sign in.",
    };
  }
  redirect("/expenses");
}

export async function signOut() {
  const supabase = await createClient();
  await supabase.auth.signOut();
  redirect("/");
}

export async function createExpense(_state: ActionState, formData: FormData): Promise<ActionState> {
  try {
    const created = await api<Expense>("/api/expenses", {
      method: "POST",
      body: JSON.stringify(expenseBody(formData)),
    });
    revalidatePath("/expenses");
    redirect(`/expenses/${created.id}`);
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
}

export async function updateExpense(
  id: string,
  _state: ActionState,
  formData: FormData,
): Promise<ActionState> {
  try {
    await api(`/api/expenses/${id}`, {
      method: "PATCH",
      body: JSON.stringify(expenseBody(formData)),
    });
    revalidatePath("/expenses");
    revalidatePath(`/expenses/${id}`);
    redirect(`/expenses/${id}`);
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
}

export async function approveExpense(id: string) {
  await api(`/api/expenses/${id}/approve`, { method: "POST" });
  revalidatePath("/expenses");
  revalidatePath("/reports");
  revalidatePath(`/expenses/${id}`);
}

export async function rejectExpense(id: string, formData: FormData) {
  await api(`/api/expenses/${id}/reject`, {
    method: "POST",
    body: JSON.stringify({ note: String(formData.get("note") || "") }),
  });
  revalidatePath("/expenses");
  revalidatePath("/reports");
  revalidatePath(`/expenses/${id}`);
}

export async function deleteExpense(id: string) {
  await api(`/api/expenses/${id}`, { method: "DELETE" });
  revalidatePath("/expenses");
  revalidatePath("/reports");
  redirect("/expenses");
}

export async function createToken(_state: ActionState, formData: FormData): Promise<ActionState> {
  try {
    const created = await api<{ token: string }>("/api/mcp-tokens", {
      method: "POST",
      body: JSON.stringify({ label: String(formData.get("label") || "Claude") }),
    });
    revalidatePath("/connect");
    return { token: created.token };
  } catch (error) {
    if (error instanceof ApiError) return { error: error.message };
    throw error;
  }
}

export async function revokeToken(id: string) {
  await api(`/api/mcp-tokens/${id}`, { method: "DELETE" });
  revalidatePath("/connect");
}
