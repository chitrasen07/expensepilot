"use client";

export function ConfirmSubmit({
  action,
  label,
  message,
}: {
  action: () => Promise<void>;
  label: string;
  message: string;
}) {
  return (
    <form
      action={action}
      onSubmit={(event) => {
        if (!confirm(message)) event.preventDefault();
      }}
    >
      <button className="btn-quiet" type="submit">
        {label}
      </button>
    </form>
  );
}
