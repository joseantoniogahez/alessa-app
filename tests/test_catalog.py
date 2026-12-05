import sqlite3
from contextlib import closing
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from alessa.catalog import Catalog
from alessa.database import APPLICATION_ID, MIGRATIONS, connect
from alessa.domain.catalog import CustomerDetails, DuplicateProductNameError, OpeningStock, ProductDetails


def test_opening_stock_persists_with_cost_and_movement_across_reopen(tmp_path: Path) -> None:
    path = tmp_path / "data" / "alessa.sqlite3"
    catalog = Catalog(path, lambda: datetime(2026, 12, 5, 5, 30, tzinfo=UTC))
    product_id = catalog.add_product(
        ProductDetails.from_input("Perfume 100 ml", "450.25", "500"),
        OpeningStock.from_input("3", "120.10"),
    )
    reopened = Catalog(path)
    (product,) = reopened.products()
    (movement,) = reopened.movements(product_id)
    assert (product.available, product.shortage) == (3, 0)
    assert product.details.cash_minor == 45_025
    assert (movement.kind, movement.quantity, movement.occurred_on) == ("opening", 3, date(2026, 12, 4))
    with closing(connect(path)) as connection:
        lot = connection.execute("SELECT quantity_received, unit_cost_minor, recorded_at FROM inventory_lot").fetchone()
        assert tuple(lot) == (3, 12_010, "2026-12-05T05:30:00+00:00")
        assert connection.execute("PRAGMA application_id").fetchone()[0] == APPLICATION_ID
        assert connection.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_duplicate_names_use_unicode_lowercase_and_preserve_spelling(tmp_path: Path) -> None:
    catalog = Catalog(tmp_path / "alessa.sqlite3")
    identifier = catalog.add_product(ProductDetails.from_input("Ámbar 30 ml", "100", "110"))
    other = catalog.add_product(ProductDetails.from_input("Ámbar 60 ml", "150", "160"))
    with pytest.raises(DuplicateProductNameError):
        catalog.add_product(ProductDetails.from_input("ÁMBAR 30 ML", "200", "210"))
    with pytest.raises(DuplicateProductNameError):
        catalog.edit_product(other, ProductDetails.from_input("ámbar 30 ml", "100", "110"))
    catalog.edit_product(identifier, ProductDetails.from_input("ÁMBAR 30 ML", "120", "130"))
    products = {product.id: product for product in catalog.products()}
    assert products[identifier].details == ProductDetails("ÁMBAR 30 ML", 12_000, 13_000)
    assert products[identifier].available == 0
    assert catalog.movements(identifier) == []


def test_product_edit_keeps_lot_and_movements(tmp_path: Path) -> None:
    catalog = Catalog(tmp_path / "alessa.sqlite3")
    identifier = catalog.add_product(ProductDetails.from_input("Lima", "100", "110"), OpeningStock(1, 0))
    opening = catalog.movements(identifier)
    catalog.edit_product(identifier, ProductDetails.from_input("Lima 30 ml", "120", "130"))
    assert catalog.movements(identifier) == opening
    assert catalog.products()[0].available == 1


def test_customer_can_omit_phone_and_reopen(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path)
    catalog.add_customer(CustomerDetails.from_input("Cliente de prueba", " "))
    catalog.add_customer(CustomerDetails.from_input("Otra prueba", " 5550000000 "))
    assert Catalog(path).customers() == [
        CustomerDetails("Cliente de prueba", None),
        CustomerDetails("Otra prueba", "5550000000"),
    ]


@pytest.mark.parametrize(("quantity", "cost"), [("1", ""), ("", "100"), ("0", "10"), ("-1", "100"), ("1.5", "100")])
def test_rejects_incomplete_or_invalid_opening_stock(quantity: str, cost: str) -> None:
    with pytest.raises(ValueError):
        OpeningStock.from_input(quantity, cost)


@pytest.mark.parametrize("price", ["", "-0.10", "1.234", "1e999999999", "1e-999999999"])
def test_rejects_invalid_product_price(price: str) -> None:
    with pytest.raises(ValueError):
        ProductDetails.from_input("Producto", price, "100")


def test_opening_stock_is_optional_but_zero_cost_is_explicit() -> None:
    assert OpeningStock.from_input("", "") is None
    assert OpeningStock.from_input("0", "") is None
    assert OpeningStock.from_input("2", "0") == OpeningStock(2, 0)


def test_negative_movement_shows_zero_availability_and_positive_shortage(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path)
    product_id = catalog.add_product(ProductDetails.from_input("Cítrico", "100", "120"))
    with closing(connect(path)) as connection, connection:
        connection.execute(
            """
            INSERT INTO inventory_movement (id, product_id, kind, quantity_delta, occurred_on, recorded_at)
            VALUES ('simulated-sale', ?, 'sale', -2, '2026-12-04', '2026-12-04T10:00:00+00:00')
            """,
            (product_id,),
        )
    (product,) = catalog.products()
    assert (product.stock, product.available, product.shortage) == (-2, 0, 2)
    assert catalog.movements(product_id)[0].quantity == -2


def test_failed_lot_write_rolls_back_product_and_stock(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path)
    with pytest.raises(sqlite3.IntegrityError):
        catalog.add_product(ProductDetails.from_input("Prueba rollback", "100", "120"), OpeningStock(2, -1))
    assert Catalog(path).products() == []
    with closing(connect(path)) as connection:
        for table in ("inventory_lot", "inventory_movement"):
            rows = connection.execute(
                "SELECT name FROM sqlite_schema WHERE type = 'table' AND name = ?", (table,)
            ).fetchall()
            assert len(rows) == 1
        assert connection.execute("SELECT COUNT(*) FROM inventory_lot").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM inventory_movement").fetchone()[0] == 0


def test_database_preserves_an_unrelated_sqlite_file(tmp_path: Path) -> None:
    path = tmp_path / "other.sqlite3"
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("CREATE TABLE unrelated (id INTEGER)")
    with pytest.raises(ValueError, match="base de datos de Alessa"):
        Catalog(path)
    with closing(sqlite3.connect(path)) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 0
        assert connection.execute("SELECT name FROM sqlite_schema").fetchone()[0] == "unrelated"
