"""Unit tests: Product pricing and stock rules. No database needed."""
from decimal import Decimal

import pytest

from .conftest import make_product


class TestDiscount:
    def test_no_discount_when_discount_price_is_zero(self):
        p = make_product(discount_price=Decimal("0"))
        assert p.is_on_discount is False
        assert p.current_price == Decimal("5000")
        assert p.discount_percent == 0

    def test_discount_applies_when_lower_than_selling_price(self):
        p = make_product(discount_price=Decimal("4000"))
        assert p.is_on_discount is True
        assert p.current_price == Decimal("4000")
        assert p.discount_percent == 20

    # "0 (or >= selling_price) means no active discount" -- the model's own rule.
    @pytest.mark.parametrize("discount", ["5000", "6000"])
    def test_discount_equal_or_above_selling_price_is_ignored(self, discount):
        p = make_product(discount_price=Decimal(discount))
        assert p.is_on_discount is False
        assert p.current_price == Decimal("5000")
        assert p.discount_percent == 0

    def test_discount_percent_is_rounded(self):
        p = make_product(selling_price=Decimal("3000"), discount_price=Decimal("2000"))
        assert p.discount_percent == 33  # 33.33...


class TestStockFlags:
    # parametrize = the same test, once per row. Boundaries are where bugs live.
    @pytest.mark.parametrize(
        "quantity, low, out",
        [
            (10, False, False),
            (6, False, False),
            (5, True, False),   # exactly at low_stock_level counts as low
            (1, True, False),
            (0, True, True),
        ],
    )
    def test_low_and_out_of_stock(self, quantity, low, out):
        p = make_product(quantity=quantity, low_stock_level=5)
        assert p.is_low_stock is low
        assert p.is_out_of_stock is out


class TestValues:
    def test_profit_per_unit(self):
        assert make_product().profit_per_unit == Decimal("2000")

    def test_total_cost_value_is_quantity_times_cost(self):
        assert make_product(quantity=4).total_cost_value == Decimal("12000")


@pytest.mark.django_db
class TestItemCode:
    def test_item_code_is_generated_on_save(self, product):
        assert product.item_code.startswith("AWE-")
        assert len(product.item_code) == len("AWE-") + 6

    def test_item_code_avoids_confusing_characters(self, product):
        # 0/O and 1/I are excluded so codes are easy to read out on the phone.
        assert not set(product.item_code[4:]) & set("01IO")

    def test_existing_item_code_is_kept(self, db):
        p = make_product(item_code="AWE-CUSTOM")
        p.save()
        assert p.item_code == "AWE-CUSTOM"
