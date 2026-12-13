"""Shared test helpers (pytest "fixtures").

A fixture is a function pytest runs for you and passes into any test that names it
as an argument, e.g. `def test_x(customer): ...`.
"""
from decimal import Decimal

import pytest

from store.models import Customer, Product


def make_product(**overrides):
    """An UNSAVED Product with sensible defaults. Unit tests that only check
    properties (price, stock flags) never touch the database."""
    fields = dict(
        name="Shea butter",
        quantity=10,
        cost_price=Decimal("3000"),
        selling_price=Decimal("5000"),
        discount_price=Decimal("0"),
        low_stock_level=5,
    )
    fields.update(overrides)
    return Product(**fields)


@pytest.fixture
def product(db):
    """A SAVED Product (the `db` fixture gives this test database access)."""
    p = make_product()
    p.save()
    return p


@pytest.fixture
def customer(db):
    return Customer.objects.create(name="Amina", whatsapp_number="+2348012345678")
