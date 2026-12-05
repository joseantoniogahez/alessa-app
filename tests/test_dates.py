from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from alessa.domain.dates import audit_timestamp, business_today, cash_due_date


def test_mexico_city_business_date_changes_at_local_midnight() -> None:
    assert business_today(lambda: datetime(2026, 12, 5, 5, 59, tzinfo=UTC)) == date(2026, 12, 4)
    assert business_today(lambda: datetime(2026, 12, 5, 6, 0, tzinfo=UTC)) == date(2026, 12, 5)


def test_audit_timestamp_preserves_instant_in_utc() -> None:
    local = datetime(2026, 12, 4, 23, 45, tzinfo=timezone(timedelta(hours=-6)))
    result = audit_timestamp(local)
    assert result == datetime(2026, 12, 5, 5, 45, tzinfo=UTC)
    assert result.tzinfo is UTC


def test_rejects_instant_without_timezone() -> None:
    with pytest.raises(ValueError, match="aware datetime"):
        business_today(lambda: datetime(2026, 12, 5))


def test_cash_due_date_defaults_to_sale_date_and_accepts_override() -> None:
    sold_on = date(2026, 12, 4)
    assert cash_due_date(sold_on) == sold_on
    assert cash_due_date(sold_on, date(2026, 12, 6)) == date(2026, 12, 6)
