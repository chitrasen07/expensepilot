import os

import asyncpg
import pytest

os.environ["TEST_DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql://expensepilot:expensepilot@127.0.0.1:55432/expensepilot_test",
)
TEST_DATABASE_URL = os.environ["TEST_DATABASE_URL"]
database_name = TEST_DATABASE_URL.rsplit("/", 1)[-1].split("?")[0]
if database_name != "expensepilot_test":
    raise RuntimeError("Tests only run against a database named expensepilot_test")

os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["SUPABASE_URL"] = "https://example.supabase.co"
os.environ["SUPABASE_JWT_SECRET"] = "test-secret-test-secret-test-secret-12"
os.environ["CORS_ORIGINS"] = "http://localhost:3000"

from app.db import migrate  # noqa: E402


async def ensure_test_database() -> None:
    admin_url = TEST_DATABASE_URL.rsplit("/", 1)[0] + "/expensepilot"
    conn = await asyncpg.connect(admin_url)
    try:
        exists = await conn.fetchval(
            "select 1 from pg_database where datname = 'expensepilot_test'"
        )
        if not exists:
            await conn.execute("create database expensepilot_test")
    finally:
        await conn.close()


@pytest.fixture
async def pool():
    await ensure_test_database()
    test_pool = await asyncpg.create_pool(TEST_DATABASE_URL, min_size=1, max_size=5, statement_cache_size=0)
    async with test_pool.acquire() as conn:
        await migrate(conn)
    yield test_pool
    await test_pool.close()


@pytest.fixture(autouse=True)
async def clean_database(pool):
    async with pool.acquire() as conn:
        await conn.execute("truncate table workspaces cascade")
    yield
