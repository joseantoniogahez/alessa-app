from alessa.domain.catalog import Product, ProductDetails
from alessa.sales_view import SaleLineFields


def test_manually_edited_price_survives_when_it_matches_another_mode_default() -> None:
    product = Product("perfume", ProductDetails("Perfume", 15_000, 18_000), 1)
    line = SaleLineFields({product.id: product})
    line.product.value = product.id
    line.suggest_price("cash", product_changed=True)
    assert line.read().unit_price_minor == 15_000

    line.suggest_price("installments")
    assert line.read().unit_price_minor == 18_000
    line.suggest_price("cash")
    assert line.read().unit_price_minor == 15_000

    line.price.value = "180.00"
    line.suggest_price("installments")
    line.suggest_price("cash")
    assert line.read().unit_price_minor == 18_000
