"""Integration tests: products (restock, archive, visibility) and admin auth."""
from decimal import Decimal

import pytest

from store.models import Expense, Product, Visit

pytestmark = pytest.mark.django_db


def result_ids(response):
    data = response.data
    rows = data["results"] if isinstance(data, dict) and "results" in data else data
    return {row["id"] for row in rows}


# --- restock ---------------------------------------------------------------
def test_restock_adds_quantity_updates_price_and_records_expense(admin_client, product):
    r = admin_client.post(
        f"/api/products/{product.id}/restock/",
        {"quantity_added": 5, "cost_price": "3500", "selling_price": "6000"},
        format="json",
    )
    assert r.status_code == 201, r.data
    product.refresh_from_db()
    assert product.quantity == 15
    assert product.selling_price == Decimal("6000")   # new price for ALL units
    assert product.cost_price == Decimal("3000")      # existing stock cost unchanged
    expense = Expense.objects.get(product=product)
    assert expense.type == "restock"
    assert expense.amount == Decimal("17500")         # 5 x 3500


@pytest.mark.parametrize("qty", [0, -3])
def test_restock_needs_a_positive_quantity(admin_client, product, qty):
    r = admin_client.post(
        f"/api/products/{product.id}/restock/",
        {"quantity_added": qty, "cost_price": "3500", "selling_price": "6000"},
        format="json",
    )
    assert r.status_code == 400
    assert Expense.objects.count() == 0


# --- archive & visibility ----------------------------------------------------
def test_delete_archives_instead_of_deleting(admin_client, api_client, product):
    r = admin_client.delete(f"/api/products/{product.id}/")
    assert r.status_code == 200
    assert Product.objects.filter(pk=product.id, is_active=False).exists()
    assert product.id not in result_ids(api_client.get("/api/products/"))


def test_customers_only_see_active_visible_products(api_client, product):
    hidden = Product.objects.create(name="Hidden", selling_price=Decimal("1"), is_visible=False)
    archived = Product.objects.create(name="Archived", selling_price=Decimal("1"), is_active=False)

    ids = result_ids(api_client.get("/api/products/"))
    assert product.id in ids
    assert hidden.id not in ids and archived.id not in ids
    assert api_client.get(f"/api/products/{hidden.id}/").status_code == 404


def test_admin_can_list_hidden_and_archived_when_asking(admin_client, product):
    hidden = Product.objects.create(name="Hidden", selling_price=Decimal("1"), is_visible=False)
    r = admin_client.get("/api/products/", {"include_hidden": 1, "include_inactive": 1})
    assert hidden.id in result_ids(r)


# --- auth --------------------------------------------------------------------
@pytest.mark.parametrize(
    "method, url",
    [
        ("post", "/api/products/"),
        ("get", "/api/orders/"),
        ("get", "/api/customers/"),
        ("get", "/api/expenses/"),
        ("get", "/api/dashboard/summary/"),
    ],
)
def test_admin_endpoints_need_login(api_client, method, url):
    assert getattr(api_client, method)(url).status_code == 401


def test_dashboard_works_for_admin(admin_client, product):
    assert admin_client.get("/api/dashboard/summary/").status_code == 200


def test_staff_login_returns_a_token(api_client, admin_user):
    r = api_client.post("/api/auth/login/", {"username": "admin", "password": "test-password"})
    assert r.status_code == 200
    assert r.data["token"]


def test_wrong_password_is_rejected(api_client, admin_user):
    r = api_client.post("/api/auth/login/", {"username": "admin", "password": "nope"})
    assert r.status_code == 401


def test_non_staff_user_cannot_log_in(api_client, db):
    from django.contrib.auth import get_user_model

    get_user_model().objects.create_user(username="shopper", password="pw-12345")
    r = api_client.post("/api/auth/login/", {"username": "shopper", "password": "pw-12345"})
    assert r.status_code == 401


# --- visit tracking -------------------------------------------------------------
IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
          "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")


def test_track_records_a_visit(api_client):
    r = api_client.post("/api/track/", {"path": "/shop"}, HTTP_USER_AGENT=IPHONE)
    assert r.status_code == 201
    visit = Visit.objects.get()
    assert (visit.device_type, visit.os, visit.path) == ("mobile", "iOS", "/shop")


def test_track_ignores_bots(api_client):
    r = api_client.post("/api/track/", {"path": "/"}, HTTP_USER_AGENT="Googlebot/2.1")
    assert r.status_code == 204
    assert Visit.objects.count() == 0
