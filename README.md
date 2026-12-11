# ExpensePilot

ExpensePilot is a business expense ledger. People create, review, and report expenses. Claude can file a receipt by calling a remote MCP server. The application stores the rows. It does not call an AI API and it does not contain an AI API key.

## Architecture

- `web` is a Next.js application. It handles the interface and Supabase Auth sessions.
- `api` is one FastAPI process. REST routes and the MCP server call the same expense service.
- PostgreSQL stores workspaces, expenses, and hashed connector tokens. Amounts are `numeric(12,2)`.
- Supabase Auth issues the user JWT. The API checks it with the project's JWKS, or with `SUPABASE_JWT_SECRET` when the token uses HS256.
- Claude connects to `https://<api-host>/mcp` with `Authorization: Bearer <token>`. FastMCP serves that endpoint over Streamable HTTP.

A connector token belongs to one workspace. Claude's requests can read and write only that workspace. Approval stays in the web application.

## Local setup

Requirements: Node 22, Python 3.12, and Docker.

```powershell
docker compose up -d
copy .env.example .env
```

Paste Supabase values into the root `.env`. Projects created after 1 October 2025 sign access tokens with an asymmetric key. Leave `SUPABASE_JWT_SECRET` empty for those. Paste the legacy JWT secret only when the current key on Settings → JWT Keys is HS256. After the URL is set, `python -m app.auth` prints the published algorithms and does not print keys.

The API applies `api/migrations` on startup, locally and in production, and records them in `schema_migrations`. `python -m app.db` applies the same files without serving traffic. Use the Supabase direct connection (host `db.<project-ref>.supabase.co`, port 5432) for `DATABASE_URL`.

```powershell
cd api
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --reload --port 8000
```

```powershell
cd web
npm install
npm run dev
```

Open http://localhost:3000. The local database password in `.env.example` is only for the Docker database.

Create the test database once:

```powershell
docker exec expensepilot-db psql -U expensepilot -d expensepilot -c "create database expensepilot_test"
cd api
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m ruff check app tests
```

Frontend checks:

```powershell
cd web
npm run lint
npm run typecheck
npm run build
```

## Claude

Claude custom connectors accept a fixed credential in a request header (`static_headers` in [Authentication for connectors](https://claude.com/docs/connectors/building/authentication)). `authorization` is one of the header names Claude allows without a review. This API reads that bearer token. It does not run an OAuth server, because the connector acts as the workspace rather than as each Claude user.

1. Deploy the API on a public HTTPS URL. Claude requires port 443 and cannot reach localhost.
2. Sign in, open Connect Claude, and create a token. It is shown once.
3. In Claude, add a custom connector at `https://<api-host>/mcp` and choose API key, not OAuth.
4. If the dialog says Send as, choose Authorization: Bearer and paste the token alone. If it says Request headers, set the name to `authorization` and the value to `Bearer <token>`.
5. Ask Claude to file a receipt. The row stays pending until you approve or reject it in ExpensePilot.

Set `MCP_PUBLIC_URL` when the browser's `API_URL` is not the public HTTPS address Claude will call. A deployed connector has not been verified from Claude.ai yet.

Tools: `create_expense`, `bulk_create_expenses`, `list_expenses`, `get_expense`, `update_expense`, `get_expense_summary`, `get_expense_categories`.

On Team and Enterprise plans the same connector token is shared by the organization. It acts as the workspace owner, not as each individual member. Use one ExpensePilot workspace per connector.

## Deployment

Vercel hosts the web app. Render or Railway hosts the API. Set the variables in each host's dashboard. Do not commit `.env`.

Web, with the Vercel project root set to `web`:

- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `API_URL` set to the public API origin, such as `https://expensepilot-api.onrender.com`
- `MCP_PUBLIC_URL` set to `https://<api-host>/mcp` when that differs from `API_URL/mcp`

API on Render: apply `render.yaml` from the repository root. The service builds `api/Dockerfile`, listens on `PORT`, and checks `/health`. Set `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_JWT_SECRET` (empty for ES256 or RS256), and `CORS_ORIGINS` to the Vercel origin.

API on Railway: create the service with its root directory set to `api`. `api/railway.toml` builds the Dockerfile there. Set the same variables. The container reads `PORT`.

Use one API replica. A Streamable HTTP session stays in that process. Use the `postgres` database role. Row level security is on and no policies are granted to `anon` or `authenticated`, so the Data API cannot read these tables. The API enforces workspace scope itself. Do not add a service-role key or an AI key.

Migrations run when the API process starts, against whichever database `DATABASE_URL` points at. `python -m app.db` runs that same step on its own.

## What is not included

Supabase credentials are not in this repository. Until `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and the database URL point at your project, registration and login cannot succeed. The expense service, REST API, and MCP server were tested against a local Postgres database.
