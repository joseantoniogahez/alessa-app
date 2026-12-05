from datetime import date
from io import BytesIO

from xlsxwriter import Workbook  # type: ignore[import-untyped]
from xlsxwriter.format import Format  # type: ignore[import-untyped]
from xlsxwriter.worksheet import Worksheet  # type: ignore[import-untyped]

from alessa.domain.finance.money import from_minor_units
from alessa.domain.finance.statistics import StatisticsReport

EXCEL_MAX_CENTS = 999_999_999_999_999
EXCEL_FIRST_DATE = date(1900, 1, 1)


def export_workbook(report: StatisticsReport) -> bytes:
    output = BytesIO()
    with Workbook(output, {"in_memory": True}) as workbook:
        title = workbook.add_format({"bold": True, "font_color": "white", "bg_color": "#6B4162"})
        amount = workbook.add_format({"num_format": '"$"#,##0.00;"−$"#,##0.00'})
        day = workbook.add_format({"num_format": "dd/mm/yyyy"})
        summary = workbook.add_worksheet("Resumen")
        detail = workbook.add_worksheet("Detalle")
        summary.write_row(0, 0, ("Indicador", "Total (MXN)", "Cálculo"), title)
        summary.write_string("A10", "Fecha inicial", title)
        write_date(summary, 9, 1, report.period.start, day)
        summary.write_string("A11", "Fecha final", title)
        write_date(summary, 10, 1, report.period.end, day)
        summary.set_column("A:A", 29)
        summary.set_column("B:B", 19)
        summary.set_column("C:C", 82)
        summary.freeze_panes(1, 0)

        columns = (
            "Indicador",
            "Tipo",
            "Fecha",
            "Referencia",
            "Descripción",
            "Unidades",
            "Importe unitario (MXN)",
            "Importe aplicado (MXN)",
            "Costo provisional",
        )
        detail.write_row(0, 0, columns, title)
        detail.set_column("A:B", 29)
        detail.set_column("C:C", 13)
        detail.set_column("D:D", 38)
        detail.set_column("E:E", 37)
        detail.set_column("F:I", 24)
        detail.freeze_panes(1, 0)

        row = 1
        for number, indicator in enumerate(report.indicators(), start=1):
            summary.write_string(number, 0, indicator.label)
            write_amount(summary, number, 1, indicator.total_minor, amount)
            summary.write_string(number, 2, indicator.formula)
            for section in indicator.sections:
                for line in section.lines:
                    if detail.write_string(row, 0, indicator.label) != 0:
                        raise ValueError("El detalle excede el límite de filas de Excel. Elige un periodo más corto.")
                    detail.write_string(row, 1, section.label)
                    write_date(detail, row, 2, line.on, day)
                    detail.write_string(row, 3, line.reference)
                    if detail.write_string(row, 4, line.description) != 0:
                        raise ValueError("Una descripción excede el límite de texto de Excel.")
                    write_integer(detail, row, 5, line.quantity)
                    write_amount(detail, row, 6, line.unit_amount_minor, amount)
                    write_amount(detail, row, 7, section.sign * line.amount_minor, amount)
                    if line.provisional:
                        detail.write_string(row, 8, "Sí")
                    row += 1
        detail.autofilter(0, 0, row - 1, len(columns) - 1)
    return output.getvalue()


def write_date(sheet: Worksheet, row: int, column: int, value: date, fmt: Format) -> None:
    if value < EXCEL_FIRST_DATE:
        sheet.write_string(row, column, value.isoformat())
    else:
        sheet.write_datetime(row, column, value, fmt)


def write_amount(sheet: Worksheet, row: int, column: int, cents: int, fmt: Format) -> None:
    amount = from_minor_units(cents)
    if abs(cents) > EXCEL_MAX_CENTS:
        sheet.write_string(row, column, str(amount))
    else:
        sheet.write_number(row, column, amount, fmt)


def write_integer(sheet: Worksheet, row: int, column: int, quantity: int) -> None:
    if quantity > EXCEL_MAX_CENTS:
        sheet.write_string(row, column, str(quantity))
    else:
        sheet.write_number(row, column, quantity)
