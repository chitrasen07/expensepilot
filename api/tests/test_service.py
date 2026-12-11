from datetime import date
from uuid import UUID

import pytest

from app.errors import ExpenseError
from app.service import (
    Actor,
    ExpenseInput,
    ExpensePatch,
    ExpenseQuery,
    bulk_create_expenses,
    create_expense,
    create_mcp_token,
    delete_expense,
    ensure_workspace,
    expense_summary,
    export_expenses,
    get_expense,
    hash_token,
    list_expenses,
    review_expense,
    revoke_mcp_token,
    update_expense,
    workspace_for_token,
)

OWNER = UUID("00000000-0000-0000-0000-0000000000a1")
OTHER = UUID("00000000-0000-0000-0000-0000000000b2")


async def actor(pool, user_id: UUID, email: str) -> Actor:
    async with pool.acquire() as conn:
        workspace_id, _name = await ensure_workspace(conn, user_id, email)
    return Actor(user_id, workspace_id)


def draft(merchant: str, amount: str, category: str = "Meals", day: str = "2026-12-01") -> ExpenseInput:
    return ExpenseInput(merchant, amount, "USD", category, day, "", "")


async def test_create_stores_exact_decimal_and_rejects_bad_amounts(pool):
    owner = await actor(pool, OWNER, "ada@example.com")
    created = await create_expense(pool, owner, draft("Northwind", "1,234.50"))
    assert created["amount"] == "1234.50"
    assert created["status"] == "pending"
    comma = await create_expense(pool, owner, draft("Cafe", "18,40"))
    assert comma["amount"] == "18.40"
    with pytest.raises(ExpenseError):
        await create_expense(pool, owner, draft("Bad", "10.555"))
    with pytest.raises(ExpenseError):
        await create_expense(pool, owner, draft("Bad", "-1"))
    with pytest.raises(ExpenseError):
        await create_expense(pool, owner, draft("Bad", "10", "Not a category"))


async def test_bulk_is_all_or_nothing(pool):
    owner = await actor(pool, OWNER, "ada@example.com")
    with pytest.raises(ExpenseError):
        await bulk_create_expenses(
            pool,
            owner,
            [draft("Ok", "10.00"), draft("Bad", "5.00", "Nope")],
        )
    page = await list_expenses(pool, owner, ExpenseQuery())
    assert page["total"] == 0
    created = await bulk_create_expenses(pool, owner, [draft("A", "1.00"), draft("B", "2.00", "Travel")])
    assert len(created) == 2


async def test_filters_pagination_and_summary_keep_currencies_apart(pool):
    owner = await actor(pool, OWNER, "ada@example.com")
    await create_expense(pool, owner, draft("Northwind", "10.00", day="2026-11-02"))
    await create_expense(pool, owner, ExpenseInput("Alpine", "20.00", "EUR", "Travel", "2026-12-03"))
    await create_expense(pool, owner, draft("100%_lab", "3.00", day="2026-12-04"))
    found = await list_expenses(pool, owner, ExpenseQuery(search="100%_lab"))
    assert [item["merchant"] for item in found["items"]] == ["100%_lab"]
    page = await list_expenses(pool, owner, ExpenseQuery(limit=2, offset=0))
    assert page["total"] == 3
    assert len(page["items"]) == 2
    summary = await expense_summary(pool, owner, ExpenseQuery(date_from=date(2026, 12, 1)))
    currencies = {row["currency"] for row in summary["totals"]}
    assert currencies == {"USD", "EUR"}
    assert summary["by_category"] == []
    await review_expense(pool, owner, UUID(page["items"][0]["id"]), "approved", None)
    summary = await expense_summary(pool, owner, ExpenseQuery())
    assert summary["by_category"]
    rows = await export_expenses(pool, owner, ExpenseQuery(category="Travel"))
    assert len(rows) == 1
    assert rows[0]["currency"] == "EUR"


async def test_review_locks_edits_and_workspaces_are_isolated(pool):
    owner = await actor(pool, OWNER, "ada@example.com")
    other = await actor(pool, OTHER, "grace@example.com")
    created = await create_expense(pool, owner, draft("Taxi", "15.00", "Travel"))
    expense_id = UUID(created["id"])
    approved = await review_expense(pool, owner, expense_id, "approved", None)
    assert approved["status"] == "approved"
    assert approved["reviewed_by"] == str(OWNER)
    with pytest.raises(ExpenseError) as edit:
        await update_expense(pool, owner, expense_id, ExpensePatch(amount="16.00"))
    assert edit.value.status == 409
    with pytest.raises(ExpenseError):
        await delete_expense(pool, owner, expense_id)
    with pytest.raises(ExpenseError) as hidden:
        await get_expense(pool, other, expense_id)
    assert hidden.value.status == 404
    pending = await create_expense(pool, owner, draft("Lunch", "12.00"))
    updated = await update_expense(pool, owner, UUID(pending["id"]), ExpensePatch(description="Team lunch"))
    assert updated["description"] == "Team lunch"
    await delete_expense(pool, owner, UUID(pending["id"]))
    with pytest.raises(ExpenseError):
        await get_expense(pool, owner, UUID(pending["id"]))


async def test_connector_token_is_hashed_and_revocable(pool):
    owner = await actor(pool, OWNER, "ada@example.com")
    issued = await create_mcp_token(pool, owner.workspace_id, "Claude")
    assert issued["token"].startswith("ep_")
    assert await workspace_for_token(pool, issued["token"]) == (owner.workspace_id, OWNER)
    assert await workspace_for_token(pool, "ep_nope") is None
    async with pool.acquire() as conn:
        stored = await conn.fetchval("select token_hash from mcp_tokens")
    assert stored == hash_token(issued["token"])
    assert issued["token"] not in stored
    await revoke_mcp_token(pool, owner.workspace_id, UUID(issued["id"]))
    assert await workspace_for_token(pool, issued["token"]) is None
