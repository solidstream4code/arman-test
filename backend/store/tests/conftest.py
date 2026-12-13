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


# ---------------------------------------------------------------------------
# Integration-test helpers (API + database)
# ---------------------------------------------------------------------------
@pytest.fixture(autouse=True)
def _media_in_tmp(settings, tmp_path):
    """Uploaded files (payment proofs) go to a temp folder, never backend/media/."""
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def api_client():
    """An anonymous client, like a customer's browser."""
    from rest_framework.test import APIClient

    return APIClient()


@pytest.fixture
def admin_user(db):
    from django.contrib.auth import get_user_model

    return get_user_model().objects.create_user(
        username="admin", password="test-password", is_staff=True
    )


@pytest.fixture
def admin_client(admin_user):
    """A client logged in as a staff user (DRF token auth, like the admin UI)."""
    from rest_framework.authtoken.models import Token
    from rest_framework.test import APIClient

    client = APIClient()
    token, _ = Token.objects.get_or_create(user=admin_user)
    client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    return client


def upload(name="proof.jpg", content_type="image/jpeg", size=1024):
    """A fake uploaded file. Only size and content type matter to the API."""
    from django.core.files.uploadedfile import SimpleUploadedFile

    return SimpleUploadedFile(name, b"x" * size, content_type=content_type)
