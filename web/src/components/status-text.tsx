export function StatusText({ status }: { status: string }) {
  const tone = status === "approved" ? "text-ok" : status === "rejected" ? "text-danger" : "text-warn";
  return <span className={`capitalize ${tone}`}>{status}</span>;
}
