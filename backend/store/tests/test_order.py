"""Unit tests: money maths on orders, order items, restocks and receipts."""
import re
from decimal import Decimal

import pytest

from store.models import Order, OrderItem, Receipt, Restock

pytestmark = pytest.mark.django_db  # every test in this file may use the database


def test_order_item_total_and_profit(product, customer):
    order = Order.objects.create(customer=customer)
    item = OrderItem.objects.create(
        order=order, product=product, quantity=3,
        unit_price=Decimal("5000"), cost_price_at_sale=Decimal("3000"),
    )
    assert item.total_price == Decimal("15000")
    assert item.profit == Decimal("6000")


def test_order_total_is_sum_of_items(product, customer):
    order = Order.objects.create(customer=customer)
    OrderItem.objects.create(order=order, product=product, quantity=2, unit_price=Decimal("5000"))
    OrderItem.objects.create(order=order, product=product, quantity=1, unit_price=Decimal("4000"))
    order.recalc_total()
    assert order.total_amount == Decimal("14000")


def test_empty_order_total_is_zero(customer):
    order = Order.objects.create(customer=customer)
    order.recalc_total()
    assert order.total_amount == Decimal("0")


def test_new_order_defaults(customer):
    order = Order.objects.create(customer=customer)
    assert order.status == "pending"
    assert order.stock_reduced is False
    assert re.fullmatch(r"ORD-\d{6}-\d{4}", order.order_number)


def test_order_numbers_are_unique(customer):
    numbers = {Order.objects.create(customer=customer).order_number for _ in range(20)}
    assert len(numbers) == 20


def test_restock_total_cost(product):
    restock = Restock.objects.create(
        product=product, quantity_added=4,
        cost_price=Decimal("3500"), selling_price=Decimal("6000"),
    )
    assert restock.total_cost == Decimal("14000")


def test_receipt_number_generated(product, customer):
    receipt = Receipt.objects.create(order=Order.objects.create(customer=customer))
    assert re.fullmatch(r"RCP-[A-Z2-9]{8}", receipt.receipt_number)


def test_customer_total_spent_counts_only_satisfied_orders(customer):
    Order.objects.create(customer=customer, status="satisfied", total_amount=Decimal("10000"))
    Order.objects.create(customer=customer, status="pending", total_amount=Decimal("99999"))
    Order.objects.create(customer=customer, status="cancelled", total_amount=Decimal("5000"))
    assert customer.total_orders == 3
    assert customer.total_spent == Decimal("10000")
