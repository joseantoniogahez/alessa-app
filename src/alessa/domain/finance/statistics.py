from dataclasses import dataclass
from datetime import date
from typing import Literal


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
    unit_amount_minor: int
    quantity: int = 1
    provisional: bool = False

    @property
    def amount_minor(self) -> int:
        return self.unit_amount_minor * self.quantity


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

    def indicators(self) -> tuple[Indicator, ...]:
        sales = ReportSection("Ventas del periodo", self.sales)
        costs = ReportSection("Costo de productos vendidos", self.costs)
        spending = (
            ReportSection("Compras pagadas", self.purchases),
            ReportSection("Envío", self.shipping),
            ReportSection("Otros gastos", self.expenses),
        )
        gross = (sales, ReportSection(costs.label, costs.lines, -1))
        return (
            Indicator(sales.label, "Totales vigentes de las ventas registradas en el periodo.", (sales,)),
            Indicator(
                "Cobrado",
                "Pagos recibidos en el periodo, según su fecha efectiva.",
                (ReportSection("Pagos recibidos", self.collected),),
            ),
            Indicator(
                "Por cobrar",
                "Saldo actual de todas las ventas abiertas, de cualquier periodo.",
                (ReportSection("Ventas con saldo", self.receivable),),
            ),
            Indicator("Gastos", "Compras pagadas + envío + otros gastos pagados en el periodo.", spending),
            Indicator(costs.label, "Costo FIFO y costo provisional de las unidades vendidas en el periodo.", (costs,)),
            Indicator("Ganancia bruta estimada", "Ventas del periodo menos costo de productos vendidos.", gross),
            Indicator(
                "Ganancia después de gastos",
                "Ganancia bruta estimada menos gastos del periodo.",
                (*gross, *(ReportSection(section.label, section.lines, -1) for section in spending)),
            ),
        )
