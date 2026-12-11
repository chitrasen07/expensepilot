import { Suspense } from "react";
import { TokenCreator } from "@/components/token-creator";
import { revokeToken } from "@/lib/actions";
import { api } from "@/lib/api";
import { isClaudeReachable, mcpPublicUrl } from "@/lib/env";
import { formatDate } from "@/lib/format";
import type { McpToken } from "@/lib/types";

const tools = [
  ["create_expense", "Save one pending expense from a receipt."],
  ["bulk_create_expenses", "Save several expenses in one transaction."],
  ["list_expenses", "Read expenses in this workspace."],
  ["get_expense", "Read one expense by id."],
  ["update_expense", "Correct a pending expense. It cannot approve or reject."],
  ["get_expense_summary", "Totals from stored rows. Monthly figures are approved only."],
  ["get_expense_categories", "The category values ExpensePilot accepts."],
];

export default function ConnectPage() {
  return (
    <Suspense fallback={<p className="text-sm text-muted">Loading connector…</p>}>
      <Connect />
    </Suspense>
  );
}

async function Connect() {
  const tokens = await api<{ items: McpToken[] }>("/api/mcp-tokens");
  const url = mcpPublicUrl();
  const reachable = isClaudeReachable(url);
  return (
    <div className="grid max-w-3xl gap-8">
      <div>
        <h1 className="text-2xl font-medium tracking-tight">Connect Claude</h1>
        <p className="mt-3 text-sm leading-6 text-muted">
          Claude files a receipt by calling this API. ExpensePilot checks the fields and stores a pending expense.
          There is no Anthropic API key in this application. The connector uses one workspace token, sent as a
          static Authorization header. That is a supported custom-connector credential. It is not a separate login
          for each Claude user.
        </p>
      </div>
      <ol className="grid list-decimal gap-3 pl-5 text-sm leading-6">
        <li>Deploy the API on public HTTPS. Claude connects on port 443 and cannot reach localhost.</li>
        <li>Create a token below. It is shown once. ExpensePilot stores only its hash, for this workspace.</li>
        <li>
          In Claude, open Customize, then Connectors, and add a custom connector. Server URL:{" "}
          <code>{url || "Set API_URL or MCP_PUBLIC_URL"}</code>
        </li>
        <li>
          Choose API key, not OAuth. If the dialog says Send as, choose Authorization: Bearer and paste the token
          alone. If it says Request headers, set the name to <code>authorization</code> and the value to{" "}
          <code>Bearer</code>, a space, and the token. Claude sends that value unchanged.
        </li>
        <li>Ask Claude to file a receipt. Refresh Expenses. The row stays pending until you approve or reject it.</li>
      </ol>
      {reachable ? null : (
        <p className="text-sm text-warn">
          The URL above is not a public HTTPS address without a port. Claude.ai cannot call it until you set
          MCP_PUBLIC_URL to the deployed API, for example https://api.example.com/mcp.
        </p>
      )}
      <section className="grid gap-3">
        <h2 className="font-medium">Connector token</h2>
        <TokenCreator />
        {tokens.items.length === 0 ? (
          <p className="text-sm text-muted">No tokens yet.</p>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Label</th>
                <th>Created</th>
                <th>State</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {tokens.items.map((token) => (
                <tr key={token.id}>
                  <td>{token.label}</td>
                  <td>{formatDate(token.created_at)}</td>
                  <td>{token.revoked_at ? "Revoked" : "Active"}</td>
                  <td>
                    {token.revoked_at ? null : (
                      <form action={revokeToken.bind(null, token.id)}>
                        <button className="btn-quiet" type="submit">
                          Revoke
                        </button>
                      </form>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
      <section>
        <h2 className="mb-2 font-medium">Tools</h2>
        <table className="data-table">
          <thead>
            <tr>
              <th>Tool</th>
              <th>Purpose</th>
            </tr>
          </thead>
          <tbody>
            {tools.map(([name, purpose]) => (
              <tr key={name}>
                <td className="font-mono text-[13px]">{name}</td>
                <td>{purpose}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
