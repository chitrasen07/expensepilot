"use client";

import { useActionState } from "react";
import { type ActionState } from "@/lib/types";

export function AuthForm({
  action,
  submit,
  next,
  children,
}: {
  action: (state: ActionState, formData: FormData) => Promise<ActionState>;
  submit: string;
  next?: string;
  children: React.ReactNode;
}) {
  const [state, formAction, pending] = useActionState(action, {});
  return (
    <form action={formAction} className="grid gap-4">
      {next ? <input type="hidden" name="next" value={next} /> : null}
      {children}
      {state.error ? <p className="form-error">{state.error}</p> : null}
      {state.message ? <p className="text-sm text-muted">{state.message}</p> : null}
      <button className="btn" type="submit" disabled={pending}>
        {pending ? "Please wait…" : submit}
      </button>
    </form>
  );
}
