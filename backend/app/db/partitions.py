from datetime import date

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

PARTITIONED_TABLES = frozenset({"restrictions", "train_schedules"})


def _next_month(year: int, month: int) -> tuple[int, int]:
    if month == 12:
        return year + 1, 1
    return year, month + 1


def iter_months(start: date, end: date) -> list[tuple[int, int]]:
    """Return inclusive list of (year, month) pairs from start to end."""
    months: list[tuple[int, int]] = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        months.append((year, month))
        year, month = _next_month(year, month)
    return months


def build_partition_ddl(table_name: str, year: int, month: int) -> str:
    if table_name not in PARTITIONED_TABLES:
        raise ValueError(f"Unsupported partitioned table: {table_name}")
    next_year, next_month = _next_month(year, month)
    part_name = f"{table_name}_{year:04d}_{month:02d}"
    range_from = f"{year:04d}-{month:02d}-01 00:00:00+00"
    range_to = f"{next_year:04d}-{next_month:02d}-01 00:00:00+00"
    return (
        f"CREATE TABLE IF NOT EXISTS {part_name} "
        f"PARTITION OF {table_name} "
        f"FOR VALUES FROM ('{range_from}') TO ('{range_to}')"
    )


async def ensure_monthly_partitions(
    conn: AsyncConnection,
    table_name: str,
    start: date,
    end: date,
) -> list[str]:
    """Ensure monthly child partitions exist for the given inclusive date range."""
    created: list[str] = []
    for year, month in iter_months(start, end):
        ddl = build_partition_ddl(table_name, year, month)
        await conn.execute(text(ddl))
        created.append(f"{table_name}_{year:04d}_{month:02d}")
    return created
