from datetime import date

from alessa.domain.dates import cash_due_date
from alessa.domain.finance.balances import SaleBalance


def opening_balance(total_minor: int, initial_minor: int) -> SaleBalance:
    if not 0 <= initial_minor <= total_minor:
        raise ValueError("El pago inicial debe estar entre cero y el total de la venta.")
    return SaleBalance(total_minor, initial_minor)


def initial_due_date(balance: SaleBalance, mode: str, sold_on: date, selected_on: date | None) -> date | None:
    if balance.is_settled:
        return None
    if mode == "cash":
        return cash_due_date(sold_on, selected_on)
    if selected_on is None:
        raise ValueError("Indica la fecha del próximo abono.")
    return selected_on
