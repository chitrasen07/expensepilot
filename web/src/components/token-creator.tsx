"use client";

import { useActionState } from "react";
import { createToken } from "@/lib/actions";

export function TokenCreator() {
  const [state, action, pending] = useActionState(createToken, {});
  return (
    <form action={action} className="grid max-w-md gap-3">
      <label className="field">
        Label
        <input name="label" defaultValue="Claude" maxLength={40} required />
      </label>
      <button className="btn w-fit" type="submit" disabled={pending}>
        {pending ? "Creating…" : "Create token"}
      </button>
      {state.error ? <p className="form-error">{state.error}</p> : null}
      {state.token ? (
        <label className="field">
          Token, shown once
          <input className="font-mono" readOnly value={state.token} onFocus={(event) => event.currentTarget.select()} />
        </label>
      ) : null}
    </form>
  );
}
