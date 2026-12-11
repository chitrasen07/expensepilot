from pathlib import Path

import asyncpg

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"
pool: asyncpg.Pool | None = None


async def connect(database_url: str) -> None:
    global pool
    if not database_url:
        raise RuntimeError("DATABASE_URL is not set")
    pool = await asyncpg.create_pool(
        database_url,
        min_size=1,
        max_size=10,
        command_timeout=30,
        statement_cache_size=0,
    )
    async with pool.acquire() as conn:
        await migrate(conn)


async def disconnect() -> None:
    global pool
    if pool is not None:
        await pool.close()
        pool = None


def require_pool() -> asyncpg.Pool:
    if pool is None:
        raise RuntimeError("Database pool is not connected")
    return pool


async def migrate(conn: asyncpg.Connection) -> None:
    await conn.execute(
        """
        create table if not exists schema_migrations (
          version text primary key,
          applied_at timestamptz not null default now()
        )
        """
    )
    for path in sorted(MIGRATIONS.glob("*.sql")):
        applied = await conn.fetchval(
            "select 1 from schema_migrations where version = $1", path.name
        )
        if applied:
            continue
        async with conn.transaction():
            await conn.execute(path.read_text(encoding="utf-8"))
            await conn.execute("insert into schema_migrations (version) values ($1)", path.name)


def main() -> None:
    import asyncio

    from app.config import load_settings

    async def run() -> None:
        await connect(load_settings().database_url)
        await disconnect()

    asyncio.run(run())


if __name__ == "__main__":
    main()
