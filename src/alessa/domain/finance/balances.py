from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SaleBalance:
    """A sale total and its effective payments, both in cents."""

    total_minor: int
    paid_minor: int = 0

    def __post_init__(self) -> None:
        if type(self.total_minor) is not int or type(self.paid_minor) is not int:
            raise TypeError("Sale total and payments must be whole cents")
        if self.paid_minor < 0:
            raise ValueError("Paid amount cannot be negative")
        if self.total_minor < self.paid_minor:
            raise ValueError("Sale total cannot be below the amount paid")

    @property
    def outstanding_minor(self) -> int:
        return self.total_minor - self.paid_minor

    @property
    def is_settled(self) -> bool:
        return self.outstanding_minor == 0

    def with_payment(self, amount_minor: int) -> SaleBalance:
        """Apply a positive payment within the outstanding balance."""
        if type(amount_minor) is not int:
            raise TypeError("Payment must be whole cents")
        if amount_minor <= 0:
            raise ValueError("El importe del pago debe ser mayor que cero.")
        if amount_minor > self.outstanding_minor:
            raise ValueError("El importe del pago supera el saldo pendiente.")
        return SaleBalance(self.total_minor, self.paid_minor + amount_minor)

    def with_total(self, total_minor: int) -> SaleBalance:
        """Replace the agreed total while preserving effective payments."""
        return SaleBalance(total_minor, self.paid_minor)
