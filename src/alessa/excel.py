from datetime import date
from io import BytesIO

from xlsxwriter import Workbook  # type: ignore[import-untyped]
from xlsxwriter.format import Format  # type: ignore[import-untyped]
from xlsxwriter.worksheet import Worksheet  # type: ignore[import-untyped]

from alessa.domain.finance.money import from_minor_units
from alessa.domain.finance.statistics import ReportLine, StatisticsReport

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
        summary.write_row(0, 0, ("Indicador", "Total (MXN)", "Cálculo", "Área"), title)
        indicators = report.indicators()
        date_row = len(indicators) + 2
        summary.write_string(date_row, 0, "Fecha inicial", title)
        write_date(summary, date_row, 1, report.period.start, day)
        summary.write_string(date_row + 1, 0, "Fecha final", title)
        write_date(summary, date_row + 1, 1, report.period.end, day)
        summary.set_column("A:A", 29)
        summary.set_column("B:B", 19)
        summary.set_column("C:C", 82)
        summary.set_column("D:D", 21)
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
            "Costo pendiente",
            "Fecha del ajuste o revisión",
            "Historial o motivo",
            "Importe aplicado (centavos)",
        )
        detail.write_row(0, 0, columns, title)
        detail.set_column("A:B", 29)
        detail.set_column("C:C", 13)
        detail.set_column("D:D", 38)
        detail.set_column("E:E", 37)
        detail.set_column("F:I", 24)
        detail.set_column("J:J", 25)
        detail.set_column("K:K", 60)
        detail.set_column("L:L", None, None, {"hidden": True})
        detail.freeze_panes(1, 0)

        row = 1
        for number, indicator in enumerate(indicators, start=1):
            summary.write_string(number, 0, indicator.label)
            first_detail_row = row + 1
            magnitude = 0
            summary.write_string(number, 2, indicator.formula)
            summary.write_string(number, 3, indicator.area)
            for section in indicator.sections:
                for line in section.lines:
                    write_detail_line(detail, row, indicator.label, section.label, section.sign, line, amount, day)
                    magnitude += abs(line.amount_minor)
                    row += 1
            if first_detail_row <= row and magnitude <= EXCEL_MAX_CENTS:
                summary.write_formula(
                    number,
                    1,
                    f"=SUM(Detalle!L{first_detail_row}:L{row})/100",
                    amount,
                    from_minor_units(indicator.total_minor),
                )
            else:
                write_amount(summary, number, 1, indicator.total_minor, amount)
        detail.autofilter(0, 0, row - 1, len(columns) - 1)
    return output.getvalue()


def write_detail_line(
    sheet: Worksheet, row: int, indicator: str, section: str, sign: int, line: ReportLine, amount: Format, day: Format
) -> None:
    if sheet.write_string(row, 0, indicator) != 0:
        raise ValueError("El detalle excede el límite de filas de Excel. Elige un periodo más corto.")
    sheet.write_string(row, 1, section)
    write_date(sheet, row, 2, line.on, day)
    sheet.write_string(row, 3, line.reference)
    if sheet.write_string(row, 4, line.description) != 0:
        raise ValueError("Una descripción excede el límite de texto de Excel.")
    write_integer(sheet, row, 5, line.quantity)
    if line.unit_amount_minor is not None:
        write_amount(sheet, row, 6, line.unit_amount_minor, amount)
        applied = sign * line.amount_minor
        write_amount(sheet, row, 7, applied, amount)
        if abs(applied) <= EXCEL_MAX_CENTS:
            sheet.write_number(row, 11, applied)
    if line.cost_pending:
        sheet.write_string(row, 8, "Sí")
    if line.event_on is not None:
        write_date(sheet, row, 9, line.event_on, day)
    if line.note and sheet.write_string(row, 10, line.note) != 0:
        raise ValueError("Un dato del historial excede el límite de texto de Excel.")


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
