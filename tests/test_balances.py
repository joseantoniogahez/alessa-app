from typing import cast

import pytest

from alessa.domain.finance.balances import SaleBalance


def test_change_to_installments_preserves_effective_payment() -> None:
    balance = SaleBalance(50_000).with_payment(20_000)
    adjusted = balance.with_total(60_000)
    assert adjusted.paid_minor == 20_000
    assert adjusted.outstanding_minor == 40_000
    assert balance.total_minor == 50_000
    assert not adjusted.is_settled


def test_paid_sale_can_reopen_on_total_increase() -> None:
    settled = SaleBalance(50_000).with_payment(50_000)
    assert settled.is_settled
    assert settled.outstanding_minor == 0

    reopened = settled.with_total(60_000)
    assert not reopened.is_settled
    assert reopened.outstanding_minor == 10_000


def test_total_reduction_to_amount_paid_settles_sale() -> None:
    assert SaleBalance(50_000, 20_000).with_total(20_000).is_settled


def test_rejects_total_below_paid_but_uses_corrected_effective_amount() -> None:
    with pytest.raises(ValueError, match="below the amount paid"):
        SaleBalance(50_000, 20_000).with_total(15_000)
    assert SaleBalance(50_000, 10_000).with_total(15_000).outstanding_minor == 5_000


def test_zero_initial_payment_keeps_full_balance() -> None:
    assert SaleBalance(50_000, 0).outstanding_minor == 50_000


@pytest.mark.parametrize("amount", [0, -1, 30_001])
def test_rejects_invalid_additional_payment(amount: int) -> None:
    with pytest.raises(ValueError):
        SaleBalance(50_000, 20_000).with_payment(amount)


@pytest.mark.parametrize(("total", "paid"), [(True, 0), (50_000, True)])
def test_rejects_amounts_that_are_not_cents(total: int, paid: int) -> None:
    with pytest.raises(TypeError):
        SaleBalance(total, paid)


def test_rejects_negative_effective_payments() -> None:
    with pytest.raises(ValueError, match="cannot be negative"):
        SaleBalance(50_000, -1)


def test_rejects_noninteger_payment() -> None:
    with pytest.raises(TypeError):
        SaleBalance(50_000).with_payment(cast("int", 1.1))
