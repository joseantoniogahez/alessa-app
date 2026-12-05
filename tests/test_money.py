from decimal import Decimal, localcontext
from typing import cast

import pytest

from alessa.domain.finance.money import from_minor_units, to_minor_units


@pytest.mark.parametrize(
    ("amount", "expected"),
    [("0", 0), ("500.20", 50_020), (Decimal("0.0100"), 1), ("-0.01", -1)],
)
def test_exact_conversion_to_cents(amount: str | Decimal, expected: int) -> None:
    assert to_minor_units(amount) == expected


@pytest.mark.parametrize("amount", ["mal", "NaN", "Infinity", "0.001", "-1.005"])
def test_rejects_invalid_amounts_without_rounding(amount: str) -> None:
    with pytest.raises(ValueError):
        to_minor_units(amount)


def test_rejects_float_amount() -> None:
    with pytest.raises(TypeError):
        to_minor_units(cast("Decimal", 1.1))


@pytest.mark.parametrize("cents", [0, 1, -12, 9_223_372_036_854_775_807])
def test_exact_round_trip_even_with_low_decimal_precision(cents: int) -> None:
    with localcontext() as context:
        context.prec = 4
        assert to_minor_units(from_minor_units(cents)) == cents


def test_rejects_boolean_cents() -> None:
    with pytest.raises(TypeError):
        from_minor_units(True)
