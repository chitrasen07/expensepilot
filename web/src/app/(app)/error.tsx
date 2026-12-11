"use client";

export default function Error({ error, reset }: { error: Error; reset: () => void }) {
  return (
    <div className="grid max-w-lg gap-3">
      <h1 className="text-xl font-medium">This page could not be loaded</h1>
      <p className="text-sm text-muted">{error.message}</p>
      <button className="btn w-fit" type="button" onClick={reset}>
        Try again
      </button>
    </div>
  );
}
