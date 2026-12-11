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

The API applies `api/migrations` on startup, locally and in production, and records them in `schema_migrations`. `python -m app.db` applies the same files without serving traffic. Keep the local `DATABASE_URL` on Docker. Production uses the session-pooler URI described under Production database.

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

## Production database

Render and Railway reach the internet over IPv4. Supabase's direct connection (`db.<project-ref>.supabase.co`) is IPv6 unless the project has the paid IPv4 add-on, so those hosts cannot use it. Use the shared pooler in session mode instead.

In the Supabase dashboard, click **Connect**, then choose **Session pooler**. Copy that URI. It uses port **5432**, a host ending in `pooler.supabase.com`, and the user `postgres.<project-ref>`. Do not copy the direct connection, and do not copy the transaction pooler on port **6543**. Replace `[YOUR-DATABASE-PASSWORD]` with the database password. If a character in the password is reserved in a URI (`&`, `#`, `?`, or a space), percent-encode it. Keep `sslmode=require` if the dialog includes it.

Paste that string into `.env.production` as `DATABASE_URL`, and set the same value on the API host. Leave the local `.env` `DATABASE_URL` pointed at Docker. `TEST_DATABASE_URL` stays on `expensepilot_test`. The migration files create tables only. They do not copy local expenses.

The API applies `api/migrations` when it starts. `python -m app.db` runs the same step for whichever `DATABASE_URL` is in the environment. Run it against production only after `.env.production` is filled, and do not export the local database into Supabase.

## Deployment

Vercel hosts the web app. Render or Railway hosts the API. Set the variables in each host's dashboard. Do not commit `.env` or `.env.production`.

Web, with the Vercel project root set to `web`:

- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `API_URL` set to the public API origin, such as `https://expensepilot-api.onrender.com`
- `MCP_PUBLIC_URL` set to `https://<api-host>/mcp`

In Supabase, open **Authentication → URL Configuration**. Set the site URL to the Vercel origin. Add `https://<name>.vercel.app/**` to the redirect URLs, and keep the localhost entries used for development.

API on Render: apply `render.yaml` from the repository root. Leave the service root empty, set the Dockerfile path to `Dockerfile`, and set the Docker build context to `.`. The image listens on `0.0.0.0` and `PORT`, and Render checks `/health`. Set:

- `DATABASE_URL` to the session-pooler URI
- `SUPABASE_URL`
- `SUPABASE_JWT_SECRET` empty for this ES256 project
- `CORS_ORIGINS` to the Vercel origin only, such as `https://expensepilot.vercel.app`

API on Railway: create the service with its root directory set to `api`. `api/railway.toml` builds the Dockerfile there. Set the same variables.

Use one API replica. A Streamable HTTP session stays in that process. Connect as the `postgres` role through the session pooler. Row level security is on and no policies are granted to `anon` or `authenticated`, so the Data API cannot read these tables. Every expense query is scoped to the workspace in the signed-in token or the hashed connector token. Do not add a service-role key or an AI key.

## What is not deployed yet

The production database string, the Render or Railway service, and the Vercel project are not configured in this repository. Claude.ai has not called the public MCP endpoint.
