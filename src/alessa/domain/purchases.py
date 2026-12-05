from dataclasses import dataclass
from datetime import date

from alessa.domain.catalog import SQLITE_MAX_INTEGER, parse_amount


@dataclass(frozen=True, slots=True)
class PurchaseLine:
    product_id: str
    quantity: int
    unit_cost_minor: int

    def __post_init__(self) -> None:
        if not self.product_id:
            raise ValueError("Selecciona un producto en cada partida.")
        if type(self.quantity) is not int or not 0 < self.quantity <= SQLITE_MAX_INTEGER:
            raise ValueError("Escribe una cantidad entera mayor que cero.")
        if type(self.unit_cost_minor) is not int or not 0 <= self.unit_cost_minor <= SQLITE_MAX_INTEGER:
            raise ValueError("Escribe un costo unitario válido.")

    @classmethod
    def from_input(cls, product_id: str, units: str, cost: str) -> "PurchaseLine":
        units = units.strip()
        if not units.isascii() or not units.isdecimal() or len(units) > 19:
            raise ValueError("Escribe una cantidad entera mayor que cero.")
        return cls(product_id, int(units), parse_amount(cost))


@dataclass(frozen=True, slots=True)
class PurchaseDates:
    received_on: date
    paid_on: date


@dataclass(frozen=True, slots=True)
class Expense:
    name: str
    amount_minor: int
    incurred_on: date
    paid_on: date
    is_shipping: bool = False
    purchase_id: str | None = None

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Escribe el nombre del gasto.")
        if type(self.amount_minor) is not int or not 0 <= self.amount_minor <= SQLITE_MAX_INTEGER:
            raise ValueError("Escribe un importe válido para el gasto.")
        if self.purchase_id is not None and not self.is_shipping:
            raise ValueError("Solo se puede vincular el envío a una compra.")
