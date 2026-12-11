from datetime import date
from uuid import UUID

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.auth import AccessToken, TokenVerifier
from fastmcp.server.auth.auth import TokenVerificationError
from fastmcp.server.dependencies import get_access_token

from app import service
from app.db import require_pool
from app.errors import ExpenseError
from app.service import Actor, ExpenseInput, ExpensePatch, ExpenseQuery

READ = {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False}
WRITE = {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False}


class WorkspaceTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        if not token or len(token) > 200:
            return None
        try:
            found = await service.workspace_for_token(require_pool(), token)
        except RuntimeError as exc:
            raise TokenVerificationError("ExpensePilot could not verify the connector token") from exc
        if found is None:
            return None
        workspace_id, owner_id = found
        return AccessToken(
            token=token,
            client_id=str(workspace_id),
            subject=str(owner_id),
            scopes=["expenses"],
            claims={"iss": "expensepilot"},
        )


mcp = FastMCP(
    name="ExpensePilot",
    instructions=(
        "ExpensePilot stores business expenses for the workspace connected by the bearer token. "
        "Record only fields you can read from the receipt or the user. Amounts are decimal strings "
        "such as 18.40. New expenses stay pending until a person approves them in ExpensePilot."
    ),
    auth=WorkspaceTokenVerifier(),
    mask_error_details=True,
)


def _actor() -> Actor:
    access = get_access_token()
    if access is None or not access.client_id or not access.subject:
        raise ToolError("Authentication required")
    try:
        return Actor(UUID(access.subject), UUID(access.client_id))
    except ValueError as exc:
        raise ToolError("Authentication required") from exc


def _fail(exc: ExpenseError) -> ToolError:
    return ToolError(exc.message)


def _uuid(value: str) -> UUID:
    try:
        return UUID(value)
    except ValueError as exc:
        raise ToolError("expense_id must be a UUID") from exc


@mcp.tool(name="create_expense", annotations=WRITE, run_in_thread=False)
async def create_expense(
    merchant: str,
    amount: str | int | float,
    expense_date: date,
    category: str,
    currency: str = "USD",
    description: str = "",
    reference: str = "",
) -> dict:
    """Create one pending expense.

    Call this after reading a receipt. Do not guess a missing amount, date, or merchant; ask the user.
    category must be one of the values from get_expense_categories.
    """
    try:
        return await service.create_expense(
            require_pool(),
            _actor(),
            ExpenseInput(merchant, amount, currency, category, expense_date, description, reference),
        )
    except ExpenseError as exc:
        raise _fail(exc) from exc


@mcp.tool(name="bulk_create_expenses", annotations=WRITE, run_in_thread=False)
async def bulk_create_expenses(expenses: list[dict]) -> dict:
    """Create several pending expenses in one transaction.

    Each item needs merchant, amount, expense_date (YYYY-MM-DD), and category.
    Optional keys: currency, description, reference. If any item is invalid, nothing is saved.
    """
    if len(expenses) > 50:
        raise ToolError("A bulk request can include at most 50 expenses")
    drafts: list[ExpenseInput] = []
    for index, item in enumerate(expenses, start=1):
        if not isinstance(item, dict):
            raise ToolError(f"Expense {index} must be an object")
        try:
            drafts.append(
                ExpenseInput(
                    merchant=str(item["merchant"]),
                    amount=item["amount"],
                    currency=str(item.get("currency") or "USD"),
                    category=str(item["category"]),
                    expense_date=str(item["expense_date"]),
                    description=str(item.get("description") or ""),
                    reference=str(item.get("reference") or ""),
                )
            )
        except KeyError as exc:
            raise ToolError(f"Expense {index} is missing {exc.args[0]}") from exc
    try:
        created = await service.bulk_create_expenses(require_pool(), _actor(), drafts)
    except ExpenseError as exc:
        raise _fail(exc) from exc
    return {"count": len(created), "expenses": created}


@mcp.tool(name="list_expenses", annotations=READ, run_in_thread=False)
async def list_expenses(
    status: str | None = None,
    category: str | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = 25,
    offset: int = 0,
) -> dict:
    """List expenses in this workspace. Dates are YYYY-MM-DD. status is pending, approved, or rejected."""
    try:
        return await service.list_expenses(
            require_pool(),
            _actor(),
            ExpenseQuery(status, category, search, date_from, date_to, limit, offset),
        )
    except ExpenseError as exc:
        raise _fail(exc) from exc


@mcp.tool(name="get_expense", annotations=READ, run_in_thread=False)
async def get_expense(expense_id: str) -> dict:
    """Get one expense in this workspace by its UUID."""
    try:
        return await service.get_expense(require_pool(), _actor(), _uuid(expense_id))
    except ExpenseError as exc:
        raise _fail(exc) from exc


@mcp.tool(name="update_expense", annotations=WRITE, run_in_thread=False)
async def update_expense(
    expense_id: str,
    merchant: str | None = None,
    amount: str | int | float | None = None,
    currency: str | None = None,
    category: str | None = None,
    expense_date: str | None = None,
    description: str | None = None,
    reference: str | None = None,
) -> dict:
    """Correct a pending expense. This cannot approve, reject, or edit a reviewed expense."""
    try:
        return await service.update_expense(
            require_pool(),
            _actor(),
            _uuid(expense_id),
            ExpensePatch(merchant, amount, currency, category, expense_date, description, reference),
        )
    except ExpenseError as exc:
        raise _fail(exc) from exc


@mcp.tool(name="get_expense_summary", annotations=READ, run_in_thread=False)
async def get_expense_summary(
    status: str | None = None,
    category: str | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict:
    """Summarize stored expenses. totals include every matching status. Category and month figures are approved only."""
    try:
        return await service.expense_summary(
            require_pool(),
            _actor(),
            ExpenseQuery(status, category, search, date_from, date_to, 1, 0),
        )
    except ExpenseError as exc:
        raise _fail(exc) from exc


@mcp.tool(name="get_expense_categories", annotations=READ, run_in_thread=False)
async def get_expense_categories() -> dict:
    """Return the only category values ExpensePilot accepts."""
    _actor()
    return {"categories": list(service.CATEGORIES)}
