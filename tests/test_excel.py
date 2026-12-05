from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from alessa.catalog import Catalog
from alessa.domain.catalog import CustomerDetails, OpeningStock, ProductDetails
from alessa.domain.finance.statistics import Period, ReportLine, StatisticsReport
from alessa.domain.purchases import Expense
from alessa.domain.sales import SaleDraft, SaleLine
from alessa.downloads import write_download
from alessa.excel import export_workbook
from alessa.purchases import Purchases
from alessa.sales import Sales
from alessa.statistics import Statistics

DAY = date(2026, 12, 5)
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def test_excel_sheets_reconcile_with_statistics_without_including_phone(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path)
    customer = catalog.add_customer(CustomerDetails("=1+1", "5550001234"))
    product = catalog.add_product(ProductDetails("Perfume", 15_000, 18_000), OpeningStock(1, 9_000))
    Sales(path).add_sale("sale", SaleDraft(customer, DAY, "cash", (SaleLine(product, 2, 15_000),), 20_000, DAY))
    Purchases(path).add_expense("ship", Expense("Envío", 8_000, DAY, DAY, True))
    report = Statistics(path).report(Period(DAY, DAY))

    with ZipFile(BytesIO(export_workbook(report))) as workbook:
        assert workbook.testzip() is None
        metadata = ElementTree.fromstring(workbook.read("xl/workbook.xml"))
        assert [item.attrib["name"] for item in metadata.findall("m:sheets/m:sheet", NS)] == ["Resumen", "Detalle"]
        shared = ElementTree.fromstring(workbook.read("xl/sharedStrings.xml"))
        strings = [text.text for text in shared.findall("m:si/m:t", NS)]
        assert "5550001234" not in strings
        assert "=1+1" in strings
        summary = ElementTree.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
        detail = ElementTree.fromstring(workbook.read("xl/worksheets/sheet2.xml"))
        assert not detail.findall(".//m:f", NS)
        assert summary.find(".//m:c[@r='B10']/m:v", NS) is not None
        assert summary.find(".//m:c[@r='B11']/m:v", NS) is not None

        expected = {indicator.label: Decimal(indicator.total_minor) / 100 for indicator in report.indicators()}
        from_detail = dict.fromkeys(expected, Decimal(0))
        for row in detail.findall("m:sheetData/m:row", NS)[1:]:
            values = [cell.findtext("m:v", namespaces=NS) or "" for cell in row]
            label = strings[int(values[0])]
            assert label is not None
            from_detail[label] += Decimal(values[7])
        assert from_detail == expected
        for row in summary.findall("m:sheetData/m:row", NS)[1:8]:
            values = [cell.findtext("m:v", namespaces=NS) or "" for cell in row]
            label = strings[int(values[0])]
            assert label is not None
            assert Decimal(values[1]) == expected[label]
        assert "Sí" in strings and "Envío" in strings


def test_file_download_keeps_existing_file(tmp_path: Path) -> None:
    name = "alessa-respaldo.sqlite3"
    first = write_download(tmp_path, name, b"original")
    second = write_download(tmp_path, name, b"next")
    assert first.read_bytes() == b"original"
    assert second.name == "alessa-respaldo-2.sqlite3"
    assert second.read_bytes() == b"next"


def test_excel_writes_amount_above_its_numeric_precision_as_exact_text() -> None:
    sale = ReportLine("sale-id", DAY, "Venta ficticia", 987_654_321_012_345_678)
    report = StatisticsReport(Period(DAY, DAY), (sale,), (), (), (), (), (), ())
    with ZipFile(BytesIO(export_workbook(report))) as workbook:
        shared = ElementTree.fromstring(workbook.read("xl/sharedStrings.xml"))
        strings = [item.text for item in shared.findall("m:si/m:t", NS)]
        summary = ElementTree.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
        cell = summary.find(".//m:c[@r='B2'][@t='s']/m:v", NS)
        assert cell is not None and cell.text is not None
        assert strings[int(cell.text)] == "9876543210123456.78"


def test_excel_keeps_dates_before_1900_readable_on_both_sheets() -> None:
    historical_day = date(1899, 12, 30)
    sale = ReportLine("sale-id", historical_day, "Venta ficticia", 5000)
    report = StatisticsReport(Period(historical_day, DAY), (sale,), (), (), (), (), (), ())
    with ZipFile(BytesIO(export_workbook(report))) as workbook:
        shared = ElementTree.fromstring(workbook.read("xl/sharedStrings.xml"))
        strings = [item.text for item in shared.findall("m:si/m:t", NS)]
        summary = ElementTree.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
        detail = ElementTree.fromstring(workbook.read("xl/worksheets/sheet2.xml"))
        for sheet, address in ((summary, "B10"), (detail, "C2")):
            cell = sheet.find(f".//m:c[@r='{address}'][@t='s']/m:v", NS)
            assert cell is not None and cell.text is not None
            assert strings[int(cell.text)] == historical_day.isoformat()
        assert summary.find(".//m:c[@r='B11']/m:v", NS) is not None
