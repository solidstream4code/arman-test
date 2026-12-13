"""Integration tests: order status changes and their stock side effects."""
from decimal import Decimal

import pytest

from store.models import Order, OrderItem

pytestmark = pytest.mark.django_db


@pytest.fixture
def order(product, customer):
    """A pending order for 3 of `product` (which has 10 in stock)."""
    o = Order.objects.create(customer=customer)
    OrderItem.objects.create(order=o, product=product, quantity=3, unit_price=Decimal("5000"))
    return o


def set_status(client, order, status):
    return client.patch(f"/api/orders/{order.id}/status/", {"status": status}, format="json")


def stock(product):
    product.refresh_from_db()
    return product.quantity


def test_confirming_reduces_stock(admin_client, order, product):
    r = set_status(admin_client, order, "confirmed")
    assert r.status_code == 200
    assert stock(product) == 7
    order.refresh_from_db()
    assert order.stock_reduced is True


def test_confirmed_then_satisfied_does_not_deduct_twice(admin_client, order, product):
    set_status(admin_client, order, "confirmed")
    set_status(admin_client, order, "satisfied")
    assert stock(product) == 7


def test_confirming_twice_does_not_deduct_twice(admin_client, order, product):
    set_status(admin_client, order, "confirmed")
    set_status(admin_client, order, "confirmed")
    assert stock(product) == 7


@pytest.mark.parametrize("undo", ["cancelled", "refunded"])
def test_cancel_or_refund_after_confirm_restores_stock(admin_client, order, product, undo):
    set_status(admin_client, order, "confirmed")
    r = set_status(admin_client, order, undo)
    assert r.status_code == 200
    assert stock(product) == 10
    order.refresh_from_db()
    assert order.stock_reduced is False


def test_cancelling_an_unconfirmed_order_leaves_stock_alone(admin_client, order, product):
    set_status(admin_client, order, "cancelled")
    assert stock(product) == 10


def test_confirming_without_enough_stock_fails_and_changes_nothing(admin_client, order, product):
    product.quantity = 2
    product.save()
    r = set_status(admin_client, order, "confirmed")
    assert r.status_code == 400
    assert "Not enough stock" in r.data["detail"]
    assert stock(product) == 2
    order.refresh_from_db()
    assert order.status == "pending"


def test_unknown_status_is_rejected(admin_client, order):
    r = set_status(admin_client, order, "shipped")
    assert r.status_code == 400


def test_customers_cannot_change_order_status(api_client, order, product):
    r = set_status(api_client, order, "confirmed")
    assert r.status_code == 401
    assert stock(product) == 10
