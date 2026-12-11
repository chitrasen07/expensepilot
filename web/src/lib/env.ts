export function envReady() {
  return Boolean(process.env.SUPABASE_URL && process.env.SUPABASE_ANON_KEY && process.env.API_URL);
}

export function mcpPublicUrl() {
  const explicit = process.env.MCP_PUBLIC_URL?.trim();
  if (explicit) return explicit.replace(/\/$/, "");
  const api = process.env.API_URL?.trim();
  if (!api) return "";
  return `${api.replace(/\/$/, "")}/mcp`;
}

export function isClaudeReachable(url: string) {
  try {
    const parsed = new URL(url);
    const local = parsed.hostname === "localhost" || parsed.hostname === "127.0.0.1";
    return parsed.protocol === "https:" && parsed.port === "" && !local;
  } catch {
    return false;
  }
}
