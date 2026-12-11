from dataclasses import dataclass
from datetime import date
from typing import Literal

REPORT_AREAS = ("Rentabilidad", "Flujo de efectivo", "Cartera")


@dataclass(frozen=True, slots=True)
class Period:
    start: date
    end: date

    def __post_init__(self) -> None:
        if self.start > self.end:
            raise ValueError("La fecha inicial debe ser anterior o igual a la fecha final.")


@dataclass(frozen=True, slots=True)
class ReportLine:
    reference: str
    on: date
    description: str
    unit_amount_minor: int | None
    quantity: int = 1
    cost_pending: bool = False
    event_on: date | None = None
    note: str = ""

    @property
    def amount_minor(self) -> int:
        return (self.unit_amount_minor or 0) * self.quantity


@dataclass(frozen=True, slots=True)
class ReportSection:
    label: str
    lines: tuple[ReportLine, ...]
    sign: Literal[1, -1] = 1

    @property
    def total_minor(self) -> int:
        return self.sign * sum(line.amount_minor for line in self.lines)


@dataclass(frozen=True, slots=True)
class Indicator:
    label: str
    formula: str
    sections: tuple[ReportSection, ...]
    area: str
    partial: bool = False

    @property
    def total_minor(self) -> int:
        return sum(section.total_minor for section in self.sections)


@dataclass(frozen=True, slots=True)
class StatisticsReport:
    period: Period
    sales: tuple[ReportLine, ...]
    collected: tuple[ReportLine, ...]
    receivable: tuple[ReportLine, ...]
    purchases: tuple[ReportLine, ...]
    shipping: tuple[ReportLine, ...]
    expenses: tuple[ReportLine, ...]
    costs: tuple[ReportLine, ...]

    price_adjustments: tuple[ReportLine, ...] = ()
    cancelled_sales: tuple[ReportLine, ...] = ()
    refunds: tuple[ReportLine, ...] = ()
    cancelled_purchases: tuple[ReportLine, ...] = ()
    restored_purchases: tuple[ReportLine, ...] = ()
    reversed_costs: tuple[ReportLine, ...] = ()

    def indicators(self) -> tuple[Indicator, ...]:
        sales = (
            ReportSection("Precios originales", self.sales),
            ReportSection("Ajustes de precio", self.price_adjustments),
            ReportSection("Cancelaciones de ventas", self.cancelled_sales, -1),
        )
        payments = ReportSection("Pagos recibidos", self.collected)
        refunds = ReportSection("Reembolsos", self.refunds)
        purchases = (
            ReportSection("Compras pagadas", self.purchases),
            ReportSection("Cancelaciones de compras", self.cancelled_purchases, -1),
            ReportSection("Restauraciones de compras", self.restored_purchases),
        )
        spending = (ReportSection("Envío", self.shipping), ReportSection("Otros gastos", self.expenses))
        costs = (
            ReportSection("Costos de venta", self.costs),
            ReportSection("Reversas de costo", self.reversed_costs, -1),
        )
        gross = (*sales, *self._reverse(costs))
        pending_by_sale: dict[str, int] = {}
        for section in costs:
            for line in section.lines:
                if line.cost_pending:
                    pending_by_sale[line.reference] = pending_by_sale.get(line.reference, 0) + (
                        section.sign * line.quantity
                    )
        pending = sum(abs(quantity) for quantity in pending_by_sale.values())
        warning = f" Cálculo parcial. Unidades con costo pendiente o su reversa: {pending}." if pending else ""
        return (
            Indicator(
                "Ventas del periodo",
                "Precios originales + ajustes − cancelaciones por su fecha.",
                sales,
                "Rentabilidad",
            ),
            Indicator("Cobrado", "Pagos recibidos por fecha efectiva.", (payments,), "Flujo de efectivo"),
            Indicator("Reembolsos", "Pagos devueltos por fecha de reembolso.", (refunds,), "Flujo de efectivo"),
            Indicator(
                "Por cobrar",
                "Saldo actual de todas las ventas abiertas, de cualquier periodo.",
                (ReportSection("Ventas con saldo", self.receivable),),
                "Cartera",
            ),
            Indicator(
                "Compras pagadas netas",
                "Compras pagadas − cancelaciones + restauraciones.",
                purchases,
                "Flujo de efectivo",
            ),
            Indicator("Gastos operativos", "Envío + otros gastos pagados en el periodo.", spending, "Rentabilidad"),
            Indicator(
                "Costo de productos vendidos",
                "Costo real por fecha de venta − reversas por fecha de cancelación." + warning,
                costs,
                "Rentabilidad",
                bool(pending),
            ),
            Indicator(
                "Ganancia bruta",
                "Ventas del periodo − costo de productos vendidos." + warning,
                gross,
                "Rentabilidad",
                bool(pending),
            ),
            Indicator(
                "Ganancia operativa",
                "Ganancia bruta − envío − otros gastos operativos." + warning,
                (*gross, *self._reverse(spending)),
                "Rentabilidad",
                bool(pending),
            ),
            Indicator(
                "Flujo neto de efectivo",
                "Cobrado − reembolsos − compras pagadas netas − envío − otros gastos pagados.",
                (payments, *self._reverse((refunds, *purchases, *spending))),
                "Flujo de efectivo",
            ),
        )

    @staticmethod
    def _reverse(sections: tuple[ReportSection, ...]) -> tuple[ReportSection, ...]:
        return tuple(
            ReportSection(section.label, section.lines, -1 if section.sign == 1 else 1) for section in sections
        )
