from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from typing import Literal

from alessa.domain.catalog import SQLITE_MAX_INTEGER, parse_amount
from alessa.domain.finance.balances import SaleBalance
from alessa.domain.finance.sales import initial_due_date, opening_balance

SaleMode = Literal["cash", "installments"]


@dataclass(frozen=True, slots=True)
class SaleLine:
    product_id: str
    quantity: int
    unit_price_minor: int

    def __post_init__(self) -> None:
        if not self.product_id:
            raise ValueError("Selecciona un producto en cada partida.")
        if type(self.quantity) is not int or not 0 < self.quantity <= SQLITE_MAX_INTEGER:
            raise ValueError("Escribe una cantidad entera mayor que cero.")
        if type(self.unit_price_minor) is not int or not 0 <= self.unit_price_minor <= SQLITE_MAX_INTEGER:
            raise ValueError("Escribe un precio unitario válido.")

    @classmethod
    def from_input(cls, product_id: str, units: str, price: str) -> "SaleLine":
        units = units.strip()
        if not units.isascii() or not units.isdecimal() or len(units) > 19:
            raise ValueError("Escribe una cantidad entera mayor que cero.")
        return cls(product_id, int(units), parse_amount(price))


def sale_total(lines: Iterable[SaleLine]) -> int:
    return sum(line.quantity * line.unit_price_minor for line in lines)


@dataclass(frozen=True, slots=True)
class SaleDraft:
    customer_id: str
    sold_on: date
    mode: SaleMode
    lines: tuple[SaleLine, ...]
    initial_minor: int
    received_on: date
    selected_due_on: date | None = None
    expected_minor: int | None = None
    balance: SaleBalance = field(init=False)
    due_on: date | None = field(init=False)

    def __post_init__(self) -> None:
        if not self.customer_id:
            raise ValueError("Selecciona un cliente.")
        if not self.lines:
            raise ValueError("Agrega al menos un producto a la venta.")
        total = sale_total(self.lines)
        if total > SQLITE_MAX_INTEGER:
            raise ValueError("El total supera el importe máximo permitido.")
        if self.expected_minor is not None and not 0 <= self.expected_minor <= SQLITE_MAX_INTEGER:
            raise ValueError("Escribe un importe esperado válido.")
        balance = opening_balance(total, self.initial_minor)
        object.__setattr__(self, "balance", balance)
        object.__setattr__(self, "due_on", initial_due_date(balance, self.mode, self.sold_on, self.selected_due_on))


@dataclass(frozen=True, slots=True)
class FifoLot:
    id: str
    available: int
    unit_cost_minor: int


def allocate_fifo(quantity: int, lots: Iterable[FifoLot]) -> tuple[list[FifoLot], int]:
    """Allocate from received lots in the order supplied by the repository."""
    allocations = []
    for lot in lots:
        used = min(quantity, lot.available)
        allocations.append(FifoLot(lot.id, used, lot.unit_cost_minor))
        quantity -= used
        if not quantity:
            break
    return allocations, quantity
