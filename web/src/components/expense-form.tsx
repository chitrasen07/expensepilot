"use client";

import { useActionState } from "react";
import { type ActionState } from "@/lib/types";

export function ExpenseForm({
  action,
  submit,
  children,
}: {
  action: (state: ActionState, formData: FormData) => Promise<ActionState>;
  submit: string;
  children: React.ReactNode;
}) {
  const [state, formAction, pending] = useActionState(action, {});
  return (
    <form action={formAction} className="grid max-w-xl gap-4">
      {children}
      {state.error ? <p className="form-error">{state.error}</p> : null}
      <button className="btn w-fit" type="submit" disabled={pending}>
        {pending ? "Saving…" : submit}
      </button>
    </form>
  );
}
