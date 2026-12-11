from datetime import date

from alessa.domain.dates import cash_due_date
from alessa.domain.finance.balances import SaleBalance


def opening_balance(total_minor: int, initial_minor: int) -> SaleBalance:
    if not 0 <= initial_minor <= total_minor:
        raise ValueError("El pago inicial debe estar entre cero y el total de la venta.")
    return SaleBalance(total_minor, initial_minor)


def initial_due_date(balance: SaleBalance, mode: str, today: date | None, selected_on: date | None) -> date | None:
    if balance.is_settled:
        return None
    if mode == "cash":
        return cash_due_date(today, selected_on) if today is not None else selected_on
    if selected_on is None:
        raise ValueError("Indica la fecha del próximo abono.")
    return selected_on


def corrected_balance(balance: SaleBalance, previous_minor: int, corrected_minor: int, *, initial: bool) -> SaleBalance:
    other_payments = SaleBalance(balance.total_minor, balance.paid_minor - previous_minor)
    if corrected_minor == 0 and initial:
        return other_payments
    return other_payments.with_payment(corrected_minor)


def adjusted_balance(balance: SaleBalance, total_minor: int) -> SaleBalance:
    if total_minor < balance.paid_minor:
        raise ValueError("El nuevo total es menor que lo cobrado. Si un abono está mal registrado, corrígelo primero.")
    return balance.with_total(total_minor)
