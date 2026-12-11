create table if not exists workspaces (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null unique,
  name text not null check (char_length(name) between 1 and 120),
  created_at timestamptz not null default now()
);

create table if not exists mcp_tokens (
  id uuid primary key default gen_random_uuid(),
  workspace_id uuid not null references workspaces (id) on delete cascade,
  token_hash text not null unique,
  label text not null check (char_length(label) between 1 and 40),
  created_at timestamptz not null default now(),
  revoked_at timestamptz
);

create index if not exists mcp_tokens_workspace_idx on mcp_tokens (workspace_id);

create table if not exists expenses (
  id uuid primary key default gen_random_uuid(),
  workspace_id uuid not null references workspaces (id) on delete cascade,
  merchant text not null check (char_length(merchant) between 1 and 200),
  amount numeric(12, 2) not null check (amount >= 0 and amount <= 9999999999.99),
  currency char(3) not null,
  category text not null,
  expense_date date not null,
  description text not null default '',
  reference text not null default '',
  status text not null default 'pending' check (status in ('pending', 'approved', 'rejected')),
  review_note text,
  created_by uuid not null,
  reviewed_by uuid,
  reviewed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (char_length(description) <= 2000),
  check (char_length(reference) <= 80),
  check (review_note is null or char_length(review_note) <= 500),
  check (currency ~ '^[A-Z]{3}$')
);

create index if not exists expenses_workspace_date_idx
  on expenses (workspace_id, expense_date desc, created_at desc);

create index if not exists expenses_workspace_status_idx
  on expenses (workspace_id, status);

create or replace function set_updated_at() returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists expenses_set_updated_at on expenses;
create trigger expenses_set_updated_at
before update on expenses
for each row execute procedure set_updated_at();

alter table workspaces enable row level security;
alter table mcp_tokens enable row level security;
alter table expenses enable row level security;

do $$
begin
  if exists (select 1 from pg_roles where rolname = 'anon') then
    execute 'revoke all on workspaces, mcp_tokens, expenses from anon';
  end if;
  if exists (select 1 from pg_roles where rolname = 'authenticated') then
    execute 'revoke all on workspaces, mcp_tokens, expenses from authenticated';
  end if;
end $$;
