from datetime import datetime, date
from typing import Optional


# Acceptable input formats from DB
_DB_FORMATS = [
    "%Y-%m-%d",            # 2024-01-31
    "%d-%m-%Y",            # 31-01-2024
    "%d-%m-%Y %H:%M:%S",   # 31-01-2024 00:00:00
]


def parse_db_date(value: str) -> Optional[date]:
    """
    Parse a date string from the database into a datetime.date object.
    Returns None if parsing fails.
    """
    if not value:
        return None

    for fmt in _DB_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    return None


def format_date_for_display(value: str) -> str:
    """
    Convert a DB date string into dd-mm-yyyy for UI display.
    Returns the original string if parsing fails.
    """
    parsed = parse_db_date(value)
    if parsed:
        return parsed.strftime("%d-%m-%Y")
    return value or ""


def today_str() -> str:
    """
    Returns today's date as dd-mm-yyyy (for initializing DateEntry).
    """
    return date.today().strftime("%d-%m-%Y")
