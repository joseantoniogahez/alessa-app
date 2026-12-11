from collections.abc import Callable
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

BUSINESS_ZONE = ZoneInfo("America/Mexico_City")


def audit_timestamp(instant: datetime) -> datetime:
    """Represent an aware instant in UTC."""
    if instant.utcoffset() is None:
        raise ValueError("An aware datetime is required")
    return instant.astimezone(UTC)


def business_today(clock: Callable[[], datetime]) -> date:
    """Get the business date from an injected clock."""
    return audit_timestamp(clock()).astimezone(BUSINESS_ZONE).date()


def cash_due_date(today: date, selected_on: date | None = None) -> date:
    """Default a cash sale's due date to the current business date."""
    return today if selected_on is None else selected_on
