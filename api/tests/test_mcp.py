import socket
import subprocess
import sys
import time
from decimal import Decimal
from uuid import UUID

import httpx
import pytest
from fastmcp import Client

from app.service import Actor, create_mcp_token, ensure_workspace

OWNER = UUID("00000000-0000-0000-0000-0000000000c3")


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture
async def mcp_server(pool):
    async with pool.acquire() as conn:
        workspace_id, _name = await ensure_workspace(conn, OWNER, "ada@example.com")
    issued = await create_mcp_token(pool, workspace_id, "Claude")
    port = free_port()
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(__import__("pathlib").Path(__file__).resolve().parents[1]),
    )
    base = f"http://127.0.0.1:{port}"
    deadline = time.time() + 20
    while time.time() < deadline:
        try:
            if httpx.get(f"{base}/health", timeout=0.5).status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.1)
    else:
        process.kill()
        raise RuntimeError("MCP server did not become healthy")
    yield base, issued["token"], Actor(OWNER, workspace_id)
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()


async def test_streamable_http_tools_write_the_database(mcp_server, pool):
    base, token, actor = mcp_server
    async with Client(f"{base}/mcp", auth=token, timeout=30) as client:
        tools = sorted(tool.name for tool in await client.list_tools())
        assert tools == [
            "bulk_create_expenses",
            "create_expense",
            "get_expense",
            "get_expense_categories",
            "get_expense_summary",
            "list_expenses",
            "update_expense",
        ]
        created = await client.call_tool(
            "create_expense",
            {
                "merchant": "Northwind",
                "amount": "18.40",
                "expense_date": "2026-12-05",
                "category": "Meals",
            },
        )
        assert created.data["merchant"] == "Northwind"
        assert created.data["amount"] == "18.40"
        assert created.data["status"] == "pending"
        listed = await client.call_tool("list_expenses", {})
        assert listed.data["total"] == 1
        categories = await client.call_tool("get_expense_categories", {})
        assert "Meals" in categories.data["categories"]
    async with pool.acquire() as conn:
        stored = await conn.fetchval(
            "select amount from expenses where workspace_id = $1", actor.workspace_id
        )
    assert stored == Decimal("18.40")
