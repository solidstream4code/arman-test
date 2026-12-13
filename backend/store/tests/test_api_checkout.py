"""Integration tests: the public checkout, end to end through the API.

Each test sends a real request through Django (URLs, permissions, serializer,
view) into the test database, then checks the response AND the database.
"""
import json
from decimal import Decimal

import pytest

from store.models import Customer, Order, Product

from .conftest import upload

pytestmark = pytest.mark.django_db

URL = "/api/checkout/"


def checkout(client, cart, **overrides):
    data = {
        "name": "Amina",
        "whatsapp_number": "+2348012345678",
        "fulfillment_method": "pickup",
        "items": json.dumps(cart),
        "payment_proof": upload(),
    }
    data.update(overrides)
    return client.post(URL, data, format="multipart")


def test_valid_checkout_creates_order_without_touching_stock(api_client, product):
    product.discount_price = Decimal("4000")
    product.save()

    r = checkout(api_client, [{"product": product.id, "quantity": 2}])

    assert r.status_code == 201, r.data
    order = Order.objects.get(order_number=r.data["order_number"])
    assert order.status == "payment_uploaded"
    assert order.total_amount == Decimal("8000")          # 2 x DISCOUNT price
    assert order.items.get().unit_price == Decimal("4000")
    assert order.customer.whatsapp_number == "+2348012345678"
    product.refresh_from_db()
    assert product.quantity == 10                          # stock drops on confirm, not here
    assert order.stock_reduced is False


def test_same_whatsapp_number_reuses_customer_and_updates_name(api_client, product):
    checkout(api_client, [{"product": product.id, "quantity": 1}])
    r = checkout(api_client, [{"product": product.id, "quantity": 1}], name="Amina Bello")

    assert r.status_code == 201
    assert Customer.objects.count() == 1
    assert Customer.objects.get().name == "Amina Bello"
    assert Order.objects.count() == 2


def test_more_than_in_stock_is_rejected_and_nothing_is_created(api_client, product):
    r = checkout(api_client, [{"product": product.id, "quantity": 11}])

    assert r.status_code == 400
    assert "Only 10" in str(r.data)
    assert Order.objects.count() == 0
    assert Customer.objects.count() == 0


def test_one_bad_line_rejects_the_whole_cart(api_client, product):
    other = Product.objects.create(name="Black soap", quantity=1, selling_price=Decimal("2000"))
    r = checkout(api_client, [
        {"product": product.id, "quantity": 1},
        {"product": other.id, "quantity": 5},
    ])
    assert r.status_code == 400
    assert Order.objects.count() == 0


@pytest.mark.parametrize(
    "overrides, field",
    [
        ({"fulfillment_method": "delivery"}, "delivery_address"),
        ({"payment_proof": ""}, "payment_proof"),
        ({"items": "[]"}, "items"),
        ({"items": "not json"}, "items"),
        ({"name": ""}, "name"),
    ],
)
def test_invalid_checkout_is_rejected(api_client, product, overrides, field):
    r = checkout(api_client, [{"product": product.id, "quantity": 1}], **overrides)
    assert r.status_code == 400
    assert field in r.data
    assert Order.objects.count() == 0


def test_archived_product_cannot_be_bought(api_client, product):
    product.is_active = False
    product.save()
    r = checkout(api_client, [{"product": product.id, "quantity": 1}])
    assert r.status_code == 400
    assert "not found" in str(r.data)


@pytest.mark.parametrize(
    "proof, ok",
    [
        (upload("p.jpg", "image/jpeg"), True),
        (upload("p.png", "image/png"), True),
        (upload("p.webp", "image/webp"), True),
        (upload("p.pdf", "application/pdf"), True),
        (upload("p.txt", "text/plain"), False),
        (upload("p.exe", "application/x-msdownload"), False),
        (upload("big.jpg", "image/jpeg", size=25 * 1024 * 1024 + 1), False),  # > 25 MB
    ],
    ids=["jpg", "png", "webp", "pdf", "txt", "exe", "26MB"],
)
def test_payment_proof_type_and_size(api_client, product, proof, ok):
    r = checkout(api_client, [{"product": product.id, "quantity": 1}], payment_proof=proof)
    assert (r.status_code == 201) is ok, r.data


# Each case builds a cart line from the real product id ("pid").
MALFORMED_LINES = {
    "qty-abc": lambda pid: {"product": pid, "quantity": "abc"},
    "qty-null": lambda pid: {"product": pid, "quantity": None},
    "qty-0": lambda pid: {"product": pid, "quantity": 0},
    "qty-missing": lambda pid: {"product": pid},
    "product-missing": lambda pid: {"quantity": 1},
    "product-abc": lambda pid: {"product": "abc", "quantity": 1},
    "not-an-object": lambda pid: "just a string",
}


@pytest.mark.parametrize("make_line", MALFORMED_LINES.values(), ids=MALFORMED_LINES.keys())
def test_malformed_cart_line_is_a_clean_400(api_client, product, make_line):
    """A malformed cart must get a 400 with a message, never a server crash (500)."""
    r = checkout(api_client, [make_line(product.id)])
    assert r.status_code == 400, r.data
    assert "items" in r.data
    assert Order.objects.count() == 0
