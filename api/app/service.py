import hashlib
import math
import secrets
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from uuid import UUID

import asyncpg

from app.errors import ExpenseError

CATEGORIES = (
    "Travel",
    "Meals",
    "Lodging",
    "Software",
    "Office",
    "Marketing",
    "Professional services",
    "Other",
)
STATUSES = ("pending", "approved", "rejected")
PAGE_SIZE = 25
MAX_PAGE_SIZE = 100
MAX_BULK = 50
MAX_EXPORT = 10_000
COLUMNS = """
    id, workspace_id, merchant, amount, currency, category, expense_date,
    description, reference, status, review_note, created_by, reviewed_by,
    reviewed_at, created_at, updated_at
"""


@dataclass(frozen=True)
class Actor:
    user_id: UUID
    workspace_id: UUID


@dataclass(frozen=True)
class ExpenseInput:
    merchant: str
    amount: Decimal | str | int | float
    currency: str
    category: str
    expense_date: date | str
    description: str = ""
    reference: str = ""


@dataclass(frozen=True)
class ExpensePatch:
    merchant: str | None = None
    amount: Decimal | str | int | float | None = None
    currency: str | None = None
    category: str | None = None
    expense_date: date | str | None = None
    description: str | None = None
    reference: str | None = None

    def is_empty(self) -> bool:
        return all(value is None for value in self.__dict__.values())


@dataclass(frozen=True)
class ExpenseQuery:
    status: str | None = None
    category: str | None = None
    search: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    limit: int = PAGE_SIZE
    offset: int = 0


def _amount_text(value: str) -> str:
    raw = value.strip().replace("$", "").replace(" ", "")
    if "," in raw and "." in raw:
        return raw.replace(",", "")
    if raw.count(",") == 1:
        whole, fraction = raw.split(",")
        if fraction.isdigit() and len(fraction) <= 2 and whole.replace("-", "").isdigit():
            return f"{whole}.{fraction}"
        if fraction.isdigit() and len(fraction) == 3:
            return whole + fraction
    return raw.replace(",", "")


def parse_amount(value: object) -> Decimal:
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ExpenseError("Amount must be a decimal number, such as 42.50")
        amount = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    elif isinstance(value, Decimal):
        amount = value
    else:
        try:
            amount = Decimal(_amount_text(str(value)))
        except InvalidOperation as exc:
            raise ExpenseError("Amount must be a decimal number, such as 42.50") from exc
    if not amount.is_finite():
        raise ExpenseError("Amount must be a decimal number, such as 42.50")
    quantized = amount.quantize(Decimal("0.01"))
    if not isinstance(value, float) and quantized != amount:
        raise ExpenseError("Amount must have at most 2 decimal places")
    if quantized < 0:
        raise ExpenseError("Amount cannot be negative")
    if quantized > Decimal("9999999999.99"):
        raise ExpenseError("Amount is too large")
    return quantized


def parse_currency(value: object) -> str:
    currency = str(value or "USD").strip().upper()
    if len(currency) != 3 or not currency.isalpha():
        raise ExpenseError("Currency must be a 3-letter ISO code")
    return currency


def parse_category(value: object) -> str:
    category = str(value or "").strip()
    if category not in CATEGORIES:
        raise ExpenseError(f"Category must be one of: {', '.join(CATEGORIES)}")
    return category


def parse_date(value: object) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError as exc:
        raise ExpenseError("Date must be YYYY-MM-DD") from exc


def clean_text(
    value: object,
    field: str,
    limit: int,
    required: bool = False,
    collapse: bool = True,
) -> str:
    text = str(value or "").strip()
    if collapse:
        text = " ".join(text.split())
    if required and not text:
        raise ExpenseError(f"{field} is required")
    if len(text) > limit:
        raise ExpenseError(f"{field} must be {limit} characters or fewer")
    return text


def normalize_input(data: ExpenseInput) -> ExpenseInput:
    return ExpenseInput(
        merchant=clean_text(data.merchant, "Merchant", 200, required=True),
        amount=parse_amount(data.amount),
        currency=parse_currency(data.currency),
        category=parse_category(data.category),
        expense_date=parse_date(data.expense_date),
        description=clean_text(data.description, "Description", 2000, collapse=False),
        reference=clean_text(data.reference, "Reference", 80),
    )


def normalize_patch(patch: ExpensePatch) -> ExpensePatch:
    if patch.is_empty():
        raise ExpenseError("Provide at least one field to update")
    return ExpensePatch(
        merchant=None if patch.merchant is None else clean_text(patch.merchant, "Merchant", 200, True),
        amount=None if patch.amount is None else parse_amount(patch.amount),
        currency=None if patch.currency is None else parse_currency(patch.currency),
        category=None if patch.category is None else parse_category(patch.category),
        expense_date=None if patch.expense_date is None else parse_date(patch.expense_date),
        description=None
        if patch.description is None
        else clean_text(patch.description, "Description", 2000, collapse=False),
        reference=None if patch.reference is None else clean_text(patch.reference, "Reference", 80),
    )


def normalize_query(query: ExpenseQuery) -> ExpenseQuery:
    status = query.status or None
    if status is not None and status not in STATUSES:
        raise ExpenseError("Status must be pending, approved, or rejected")
    category = query.category or None
    if category is not None:
        category = parse_category(category)
    search = (query.search or "").strip()
    if len(search) > 100:
        raise ExpenseError("Search must be 100 characters or fewer")
    date_from = parse_date(query.date_from) if query.date_from else None
    date_to = parse_date(query.date_to) if query.date_to else None
    if date_from and date_to and date_from > date_to:
        raise ExpenseError("The start date must be on or before the end date")
    limit = query.limit
    offset = query.offset
    if limit < 1 or limit > MAX_PAGE_SIZE:
        raise ExpenseError(f"Limit must be between 1 and {MAX_PAGE_SIZE}")
    if offset < 0:
        raise ExpenseError("Offset cannot be negative")
    return ExpenseQuery(status, category, search or None, date_from, date_to, limit, offset)


def money(value: Decimal) -> str:
    return f"{value.quantize(Decimal('0.01')):.2f}"


def expense_out(row: asyncpg.Record) -> dict:
    return {
        "id": str(row["id"]),
        "merchant": row["merchant"],
        "amount": money(row["amount"]),
        "currency": row["currency"].strip(),
        "category": row["category"],
        "expense_date": row["expense_date"].isoformat(),
        "description": row["description"],
        "reference": row["reference"],
        "status": row["status"],
        "review_note": row["review_note"],
        "created_by": str(row["created_by"]),
        "reviewed_by": str(row["reviewed_by"]) if row["reviewed_by"] else None,
        "reviewed_at": row["reviewed_at"].isoformat() if row["reviewed_at"] else None,
        "created_at": row["created_at"].isoformat(),
        "updated_at": row["updated_at"].isoformat(),
    }


def _like(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _filters(query: ExpenseQuery) -> tuple[str, list]:
    return (
        """
        workspace_id = $1
        and ($2::text is null or status = $2)
        and ($3::text is null or category = $3)
        and ($4::date is null or expense_date >= $4)
        and ($5::date is null or expense_date <= $5)
        and (
          $6::text is null
          or merchant ilike $6 escape '\\'
          or description ilike $6 escape '\\'
          or reference ilike $6 escape '\\'
        )
        """,
        [
            query.status,
            query.category,
            query.date_from,
            query.date_to,
            _like(query.search) if query.search else None,
        ],
    )


async def ensure_workspace(conn: asyncpg.Connection, owner_id: UUID, email: str | None) -> tuple[UUID, str]:
    name = (f"{email} workspace" if email else "Workspace").strip()[:120] or "Workspace"
    row = await conn.fetchrow(
        """
        insert into workspaces (owner_id, name)
        values ($1, $2)
        on conflict (owner_id) do update set owner_id = excluded.owner_id
        returning id, name
        """,
        owner_id,
        name,
    )
    return row["id"], row["name"]


async def _insert(conn: asyncpg.Connection, actor: Actor, item: ExpenseInput) -> dict:
    data = normalize_input(item)
    row = await conn.fetchrow(
        f"""
        insert into expenses (
          workspace_id, merchant, amount, currency, category, expense_date,
          description, reference, created_by
        )
        values ($1, $2, $3, $4, $5, $6, $7, $8, $9)
        returning {COLUMNS}
        """,
        actor.workspace_id,
        data.merchant,
        data.amount,
        data.currency,
        data.category,
        data.expense_date,
        data.description,
        data.reference,
        actor.user_id,
    )
    return expense_out(row)


async def create_expense(pool: asyncpg.Pool, actor: Actor, item: ExpenseInput) -> dict:
    async with pool.acquire() as conn:
        return await _insert(conn, actor, item)


async def bulk_create_expenses(pool: asyncpg.Pool, actor: Actor, items: list[ExpenseInput]) -> list[dict]:
    if not items:
        raise ExpenseError("Provide at least one expense")
    if len(items) > MAX_BULK:
        raise ExpenseError(f"A bulk request can include at most {MAX_BULK} expenses")
    prepared = [normalize_input(item) for item in items]
    async with pool.acquire() as conn:
        async with conn.transaction():
            return [await _insert(conn, actor, item) for item in prepared]


async def list_expenses(pool: asyncpg.Pool, actor: Actor, query: ExpenseQuery) -> dict:
    filters = normalize_query(query)
    where, args = _filters(filters)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"""
            select {COLUMNS}, count(*) over() as total_count
            from expenses
            where {where}
            order by expense_date desc, created_at desc
            limit $7 offset $8
            """,
            actor.workspace_id,
            *args,
            filters.limit,
            filters.offset,
        )
    total = int(rows[0]["total_count"]) if rows else await _count(pool, actor, filters)
    return {
        "items": [expense_out(row) for row in rows],
        "total": total,
        "limit": filters.limit,
        "offset": filters.offset,
    }


async def _count(pool: asyncpg.Pool, actor: Actor, filters: ExpenseQuery) -> int:
    where, args = _filters(filters)
    async with pool.acquire() as conn:
        value = await conn.fetchval(
            f"select count(*) from expenses where {where}",
            actor.workspace_id,
            *args,
        )
    return int(value)


async def get_expense(pool: asyncpg.Pool, actor: Actor, expense_id: UUID) -> dict:
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"select {COLUMNS} from expenses where id = $1 and workspace_id = $2",
            expense_id,
            actor.workspace_id,
        )
    if row is None:
        raise ExpenseError("Expense not found", 404)
    return expense_out(row)


async def update_expense(pool: asyncpg.Pool, actor: Actor, expense_id: UUID, patch: ExpensePatch) -> dict:
    changes = normalize_patch(patch)
    assignments: list[str] = []
    values: list = []
    for column in ("merchant", "amount", "currency", "category", "expense_date", "description", "reference"):
        value = getattr(changes, column)
        if value is not None:
            values.append(value)
            assignments.append(f"{column} = ${len(values)}")
    values.extend([expense_id, actor.workspace_id])
    id_param = len(values) - 1
    workspace_param = len(values)
    async with pool.acquire() as conn:
        current = await conn.fetchrow(
            "select status from expenses where id = $1 and workspace_id = $2",
            expense_id,
            actor.workspace_id,
        )
        if current is None:
            raise ExpenseError("Expense not found", 404)
        if current["status"] != "pending":
            raise ExpenseError("Only pending expenses can be edited", 409)
        row = await conn.fetchrow(
            f"""
            update expenses
            set {", ".join(assignments)}
            where id = ${id_param} and workspace_id = ${workspace_param} and status = 'pending'
            returning {COLUMNS}
            """,
            *values,
        )
    if row is None:
        raise ExpenseError("Only pending expenses can be edited", 409)
    return expense_out(row)


async def delete_expense(pool: asyncpg.Pool, actor: Actor, expense_id: UUID) -> None:
    async with pool.acquire() as conn:
        current = await conn.fetchrow(
            "select status from expenses where id = $1 and workspace_id = $2",
            expense_id,
            actor.workspace_id,
        )
        if current is None:
            raise ExpenseError("Expense not found", 404)
        if current["status"] != "pending":
            raise ExpenseError("Only pending expenses can be deleted", 409)
        await conn.execute(
            "delete from expenses where id = $1 and workspace_id = $2 and status = 'pending'",
            expense_id,
            actor.workspace_id,
        )


async def review_expense(
    pool: asyncpg.Pool,
    actor: Actor,
    expense_id: UUID,
    status: str,
    note: str | None,
) -> dict:
    if status not in ("approved", "rejected"):
        raise ExpenseError("Review status must be approved or rejected")
    review_note = None if note is None else clean_text(note, "Review note", 500)
    if status == "rejected" and not review_note:
        review_note = None
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            f"""
            update expenses
            set status = $1, review_note = $2, reviewed_by = $3, reviewed_at = now()
            where id = $4 and workspace_id = $5 and status = 'pending'
            returning {COLUMNS}
            """,
            status,
            review_note,
            actor.user_id,
            expense_id,
            actor.workspace_id,
        )
        if row is None:
            exists = await conn.fetchval(
                "select 1 from expenses where id = $1 and workspace_id = $2",
                expense_id,
                actor.workspace_id,
            )
            if not exists:
                raise ExpenseError("Expense not found", 404)
            raise ExpenseError("Only pending expenses can be reviewed", 409)
    return expense_out(row)


async def expense_summary(pool: asyncpg.Pool, actor: Actor, query: ExpenseQuery) -> dict:
    filters = normalize_query(ExpenseQuery(
        status=query.status,
        category=query.category,
        search=query.search,
        date_from=query.date_from,
        date_to=query.date_to,
        limit=1,
        offset=0,
    ))
    where, args = _filters(filters)
    async with pool.acquire() as conn:
        totals = await conn.fetch(
            f"""
            select currency, status, coalesce(sum(amount), 0) as total, count(*) as count
            from expenses
            where {where}
            group by currency, status
            order by currency, status
            """,
            actor.workspace_id,
            *args,
        )
        by_category = await conn.fetch(
            f"""
            select category, currency, coalesce(sum(amount), 0) as total, count(*) as count
            from expenses
            where {where} and status = 'approved'
            group by category, currency
            order by currency, total desc, category
            """,
            actor.workspace_id,
            *args,
        )
        by_month = await conn.fetch(
            f"""
            select to_char(expense_date, 'YYYY-MM') as month, currency,
                   coalesce(sum(amount), 0) as total, count(*) as count
            from expenses
            where {where} and status = 'approved'
            group by 1, 2
            order by 1, 2
            """,
            actor.workspace_id,
            *args,
        )
    return {
        "totals": [
            {
                "currency": row["currency"].strip(),
                "status": row["status"],
                "total": money(row["total"]),
                "count": int(row["count"]),
            }
            for row in totals
        ],
        "by_category": [
            {
                "category": row["category"],
                "currency": row["currency"].strip(),
                "total": money(row["total"]),
                "count": int(row["count"]),
            }
            for row in by_category
        ],
        "by_month": [
            {
                "month": row["month"],
                "currency": row["currency"].strip(),
                "total": money(row["total"]),
                "count": int(row["count"]),
            }
            for row in by_month
        ],
    }


async def export_expenses(pool: asyncpg.Pool, actor: Actor, query: ExpenseQuery) -> list[dict]:
    filters = normalize_query(ExpenseQuery(
        status=query.status,
        category=query.category,
        search=query.search,
        date_from=query.date_from,
        date_to=query.date_to,
        limit=1,
        offset=0,
    ))
    where, args = _filters(filters)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"""
            select {COLUMNS}
            from expenses
            where {where}
            order by expense_date desc, created_at desc
            limit $7
            """,
            actor.workspace_id,
            *args,
            MAX_EXPORT + 1,
        )
    if len(rows) > MAX_EXPORT:
        raise ExpenseError("More than 10,000 rows match. Narrow the filters and export again.")
    return [expense_out(row) for row in rows]


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def create_mcp_token(pool: asyncpg.Pool, workspace_id: UUID, label: str) -> dict:
    clean_label = clean_text(label or "Claude", "Label", 40, required=True)
    raw = f"ep_{secrets.token_urlsafe(32)}"
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            insert into mcp_tokens (workspace_id, token_hash, label)
            values ($1, $2, $3)
            returning id, label, created_at
            """,
            workspace_id,
            hash_token(raw),
            clean_label,
        )
    return {
        "id": str(row["id"]),
        "label": row["label"],
        "token": raw,
        "created_at": row["created_at"].isoformat(),
    }


async def list_mcp_tokens(pool: asyncpg.Pool, workspace_id: UUID) -> list[dict]:
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            select id, label, created_at, revoked_at
            from mcp_tokens
            where workspace_id = $1
            order by created_at desc
            """,
            workspace_id,
        )
    return [
        {
            "id": str(row["id"]),
            "label": row["label"],
            "created_at": row["created_at"].isoformat(),
            "revoked_at": row["revoked_at"].isoformat() if row["revoked_at"] else None,
        }
        for row in rows
    ]


async def revoke_mcp_token(pool: asyncpg.Pool, workspace_id: UUID, token_id: UUID) -> None:
    async with pool.acquire() as conn:
        result = await conn.execute(
            """
            update mcp_tokens
            set revoked_at = coalesce(revoked_at, now())
            where id = $1 and workspace_id = $2
            """,
            token_id,
            workspace_id,
        )
    if result.endswith("0"):
        raise ExpenseError("Token not found", 404)


async def workspace_for_token(pool: asyncpg.Pool, token: str) -> tuple[UUID, UUID] | None:
    if not token:
        return None
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            select t.workspace_id, w.owner_id
            from mcp_tokens t
            join workspaces w on w.id = t.workspace_id
            where t.token_hash = $1 and t.revoked_at is null
            """,
            hash_token(token),
        )
    if row is None:
        return None
    return row["workspace_id"], row["owner_id"]
