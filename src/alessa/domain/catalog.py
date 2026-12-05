from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

from alessa.domain.finance.money import to_minor_units

SQLITE_MAX_INTEGER = (1 << 63) - 1


class DuplicateProductNameError(ValueError):
    """The catalog already contains this name."""


def _required_name(name: str) -> str:
    if not name.strip():
        raise ValueError("Escribe un nombre.")
    return name


def parse_amount(text: str) -> int:
    try:
        value = Decimal(text)
        if not value.is_finite() or not 0 <= value <= Decimal(f"{SQLITE_MAX_INTEGER}e-2"):
            raise ValueError
        if value.is_zero():
            return 0
        if value < Decimal("0.01"):
            raise ValueError
        return to_minor_units(value)
    except (InvalidOperation, ValueError) as error:
        raise ValueError("Escribe un importe no negativo en pesos, con un máximo de dos decimales.") from error


@dataclass(frozen=True, slots=True)
class ProductDetails:
    name: str
    cash_minor: int
    installments_minor: int

    @classmethod
    def from_input(cls, name: str, cash: str, installments: str) -> "ProductDetails":
        return cls(_required_name(name), parse_amount(cash), parse_amount(installments))

    @property
    def name_key(self) -> str:
        return self.name.lower()


@dataclass(frozen=True, slots=True)
class OpeningStock:
    quantity: int
    unit_cost_minor: int

    @classmethod
    def from_input(cls, units: str, unit_cost: str) -> "OpeningStock | None":
        units = units.strip()
        unit_cost = unit_cost.strip()
        if not units and not unit_cost:
            return None
        if not units.isascii() or not units.isdecimal() or len(units) > 19:
            raise ValueError("Escribe una cantidad entera para el inventario inicial.")
        quantity = int(units)
        if quantity == 0 and not unit_cost:
            return None
        if not 0 < quantity <= SQLITE_MAX_INTEGER:
            raise ValueError("Para registrar un costo inicial, indica una cantidad válida mayor que cero.")
        if not unit_cost:
            raise ValueError("Escribe el costo unitario del inventario inicial.")
        return cls(quantity, parse_amount(unit_cost))


@dataclass(frozen=True, slots=True)
class Product:
    id: str
    details: ProductDetails
    stock: int

    @property
    def available(self) -> int:
        return max(0, self.stock)

    @property
    def shortage(self) -> int:
        return max(0, -self.stock)


@dataclass(frozen=True, slots=True)
class CustomerDetails:
    name: str
    phone: str | None

    @classmethod
    def from_input(cls, name: str, phone: str) -> "CustomerDetails":
        return cls(_required_name(name), phone.strip() or None)


@dataclass(frozen=True, slots=True)
class InventoryMovement:
    kind: str
    quantity: int
    occurred_on: date
