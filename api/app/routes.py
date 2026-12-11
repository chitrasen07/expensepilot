import csv
import io
from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict

from app.auth import CurrentUser, current_user
from app.db import require_pool
from app.service import (
    CATEGORIES,
    PAGE_SIZE,
    Actor,
    ExpenseInput,
    ExpensePatch,
    ExpenseQuery,
    create_expense,
    create_mcp_token,
    delete_expense,
    expense_summary,
    export_expenses,
    get_expense,
    list_expenses,
    list_mcp_tokens,
    review_expense,
    revoke_mcp_token,
    update_expense,
)

router = APIRouter(prefix="/api")


class ExpenseBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    merchant: str
    amount: str | int | float
    currency: str = "USD"
    category: str
    expense_date: str
    description: str = ""
    reference: str = ""

    def to_input(self) -> ExpenseInput:
        return ExpenseInput(
            self.merchant,
            self.amount,
            self.currency,
            self.category,
            self.expense_date,
            self.description,
            self.reference,
        )


class ExpensePatchBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    merchant: str | None = None
    amount: str | int | float | None = None
    currency: str | None = None
    category: str | None = None
    expense_date: str | None = None
    description: str | None = None
    reference: str | None = None

    def to_patch(self) -> ExpensePatch:
        sent = self.model_dump(exclude_unset=True)
        return ExpensePatch(**sent)


class ReviewBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    note: str | None = None


class TokenBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str = "Claude"


def actor_of(user: CurrentUser) -> Actor:
    return Actor(user.id, user.workspace_id)


def query_of(
    status: str | None,
    category: str | None,
    q: str | None,
    date_from: date | None,
    date_to: date | None,
    limit: int = PAGE_SIZE,
    offset: int = 0,
) -> ExpenseQuery:
    return ExpenseQuery(
        status=status or None,
        category=category or None,
        search=q or None,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )


@router.get("/me")
async def me(user: CurrentUser = Depends(current_user)) -> dict:
    return {
        "user_id": str(user.id),
        "email": user.email,
        "workspace_id": str(user.workspace_id),
        "workspace_name": user.workspace_name,
    }


@router.get("/categories")
async def categories(_: CurrentUser = Depends(current_user)) -> dict:
    return {"categories": list(CATEGORIES)}


@router.get("/expenses")
async def expenses(
    user: CurrentUser = Depends(current_user),
    status: str | None = None,
    category: str | None = None,
    q: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = PAGE_SIZE,
    offset: int = 0,
) -> dict:
    return await list_expenses(
        require_pool(),
        actor_of(user),
        query_of(status, category, q, date_from, date_to, limit, offset),
    )


@router.get("/expenses/summary")
async def summary(
    user: CurrentUser = Depends(current_user),
    status: str | None = None,
    category: str | None = None,
    q: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> dict:
    return await expense_summary(
        require_pool(), actor_of(user), query_of(status, category, q, date_from, date_to)
    )


@router.get("/expenses/export")
async def export_csv(
    user: CurrentUser = Depends(current_user),
    status: str | None = None,
    category: str | None = None,
    q: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> Response:
    rows = await export_expenses(
        require_pool(), actor_of(user), query_of(status, category, q, date_from, date_to)
    )
    fields = [
        "id",
        "expense_date",
        "merchant",
        "amount",
        "currency",
        "category",
        "status",
        "description",
        "reference",
        "review_note",
        "created_at",
    ]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return Response(
        buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="expenses.csv"'},
    )


@router.post("/expenses", status_code=201)
async def create(body: ExpenseBody, user: CurrentUser = Depends(current_user)) -> dict:
    return await create_expense(require_pool(), actor_of(user), body.to_input())


@router.get("/expenses/{expense_id}")
async def read(expense_id: UUID, user: CurrentUser = Depends(current_user)) -> dict:
    return await get_expense(require_pool(), actor_of(user), expense_id)


@router.patch("/expenses/{expense_id}")
async def update(
    expense_id: UUID, body: ExpensePatchBody, user: CurrentUser = Depends(current_user)
) -> dict:
    return await update_expense(require_pool(), actor_of(user), expense_id, body.to_patch())


@router.delete("/expenses/{expense_id}", status_code=204)
async def remove(expense_id: UUID, user: CurrentUser = Depends(current_user)) -> Response:
    await delete_expense(require_pool(), actor_of(user), expense_id)
    return Response(status_code=204)


@router.post("/expenses/{expense_id}/approve")
async def approve(expense_id: UUID, user: CurrentUser = Depends(current_user)) -> dict:
    return await review_expense(require_pool(), actor_of(user), expense_id, "approved", None)


@router.post("/expenses/{expense_id}/reject")
async def reject(
    expense_id: UUID, body: ReviewBody, user: CurrentUser = Depends(current_user)
) -> dict:
    return await review_expense(require_pool(), actor_of(user), expense_id, "rejected", body.note)


@router.get("/mcp-tokens")
async def tokens(user: CurrentUser = Depends(current_user)) -> dict:
    return {"items": await list_mcp_tokens(require_pool(), user.workspace_id)}


@router.post("/mcp-tokens", status_code=201)
async def create_token(body: TokenBody, user: CurrentUser = Depends(current_user)) -> dict:
    return await create_mcp_token(require_pool(), user.workspace_id, body.label)


@router.delete("/mcp-tokens/{token_id}", status_code=204)
async def revoke_token(token_id: UUID, user: CurrentUser = Depends(current_user)) -> Response:
    await revoke_mcp_token(require_pool(), user.workspace_id, token_id)
    return Response(status_code=204)
