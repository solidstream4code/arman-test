"""
Data models for the Arman Wellness Enterprise store management system.
"""
from decimal import Decimal

from django.db import models
from django.utils import timezone
from django.utils.crypto import get_random_string


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Category(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Supplier(TimeStampedModel):
    name = models.CharField(max_length=150)
    contact_person = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def amount_owed(self):
        """How much you currently owe this supplier = debts incurred − payments made."""
        debt = self.ledger.filter(entry_type="debt").aggregate(t=models.Sum("amount"))["t"] or Decimal("0")
        paid = self.ledger.filter(entry_type="payment").aggregate(t=models.Sum("amount"))["t"] or Decimal("0")
        return debt - paid


class SupplierLedger(models.Model):
    ENTRY_TYPES = [
        ("debt", "Debt incurred"),
        ("payment", "Payment made"),
    ]
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="ledger")
    entry_type = models.CharField(max_length=10, choices=ENTRY_TYPES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.entry_type} {self.amount} — {self.supplier.name}"


def generate_item_code():
    """Auto-generate a unique SKU like AWE-7F3K2Q."""
    while True:
        code = "AWE-" + get_random_string(6, allowed_chars="ABCDEFGHJKLMNPQRSTUVWXYZ23456789")
        if not Product.objects.filter(item_code=code).exists():
            return code


class Product(TimeStampedModel):
    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="products"
    )
    supplier = models.ForeignKey(
        Supplier, on_delete=models.SET_NULL, null=True, blank=True, related_name="products"
    )
    description = models.TextField(blank=True)
    quantity = models.PositiveIntegerField(default=0)
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    low_stock_level = models.PositiveIntegerField(default=5)
    # Discounted price. 0 (or >= selling_price) means no active discount.
    discount_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    image = models.ImageField(upload_to="products/", null=True, blank=True)
    item_code = models.CharField(max_length=20, unique=True, blank=True)
    is_active = models.BooleanField(default=True)  # soft delete flag
    is_visible = models.BooleanField(default=True)  # show on the customer store

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.item_code})"

    def save(self, *args, **kwargs):
        if not self.item_code:
            self.item_code = generate_item_code()
        super().save(*args, **kwargs)

    # --- pricing / discount ---
    @property
    def is_on_discount(self):
        dp = self.discount_price or Decimal("0")
        return dp > 0 and dp < (self.selling_price or Decimal("0"))

    @property
    def current_price(self):
        """The price the customer actually pays."""
        return self.discount_price if self.is_on_discount else self.selling_price

    @property
    def discount_percent(self):
        if not self.is_on_discount:
            return 0
        return round((self.selling_price - self.discount_price) / self.selling_price * 100)

    # --- derived metrics ---
    @property
    def profit_per_unit(self):
        return (self.selling_price or Decimal("0")) - (self.cost_price or Decimal("0"))

    @property
    def is_low_stock(self):
        return self.quantity <= self.low_stock_level

    @property
    def is_out_of_stock(self):
        return self.quantity <= 0

    def _satisfied_items(self):
        return self.order_items.filter(order__status="satisfied")

    @property
    def total_units_sold(self):
        return self._satisfied_items().aggregate(t=models.Sum("quantity"))["t"] or 0

    @property
    def total_revenue(self):
        return self._satisfied_items().aggregate(t=models.Sum("total_price"))["t"] or Decimal("0")

    @property
    def total_profit(self):
        return self._satisfied_items().aggregate(t=models.Sum("profit"))["t"] or Decimal("0")

    @property
    def total_cost_value(self):
        """Current inventory cost value (quantity on hand x cost price)."""
        return (self.quantity or 0) * (self.cost_price or Decimal("0"))

    @property
    def total_expenses(self):
        return self.expenses.aggregate(t=models.Sum("amount"))["t"] or Decimal("0")


class Customer(TimeStampedModel):
    name = models.CharField(max_length=150)
    whatsapp_number = models.CharField(max_length=40, unique=True)
    email = models.EmailField(blank=True)
    location = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.whatsapp_number})"

    @property
    def total_orders(self):
        return self.orders.count()

    @property
    def total_spent(self):
        return (
            self.orders.filter(status="satisfied").aggregate(t=models.Sum("total_amount"))["t"]
            or Decimal("0")
        )

    @property
    def last_purchase_date(self):
        last = self.orders.order_by("-created_at").first()
        return last.created_at if last else None


def generate_order_number():
    stamp = timezone.now().strftime("%y%m%d")
    while True:
        code = f"ORD-{stamp}-" + get_random_string(4, allowed_chars="0123456789")
        if not Order.objects.filter(order_number=code).exists():
            return code


class Order(TimeStampedModel):
    FULFILLMENT_CHOICES = [
        ("pickup", "Pickup"),
        ("delivery", "Delivery"),
    ]
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("payment_uploaded", "Payment Uploaded"),
        ("confirmed", "Confirmed"),
        ("satisfied", "Satisfied"),
        ("cancelled", "Cancelled"),
        ("refunded", "Refunded"),
    ]
    SOURCE_CHOICES = [
        ("online", "Online store"),
        ("in_store", "In-store"),
    ]

    order_number = models.CharField(max_length=30, unique=True, blank=True)
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default="online")
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="orders")
    fulfillment_method = models.CharField(
        max_length=10, choices=FULFILLMENT_CHOICES, default="pickup"
    )
    delivery_address = models.TextField(blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_proof = models.FileField(upload_to="payment_proofs/", null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    note = models.TextField(blank=True)
    stock_reduced = models.BooleanField(default=False)  # guards against double deduction

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.order_number

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = generate_order_number()
        super().save(*args, **kwargs)

    def recalc_total(self):
        self.total_amount = self.items.aggregate(t=models.Sum("total_price"))["t"] or Decimal("0")


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="order_items"
    )
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cost_price_at_sale = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    profit = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    def save(self, *args, **kwargs):
        self.total_price = (self.unit_price or Decimal("0")) * self.quantity
        self.profit = ((self.unit_price or Decimal("0")) - (self.cost_price_at_sale or Decimal("0"))) * self.quantity
        super().save(*args, **kwargs)


class Restock(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="restocks")
    supplier = models.ForeignKey(
        Supplier, on_delete=models.SET_NULL, null=True, blank=True, related_name="restocks"
    )
    quantity_added = models.PositiveIntegerField()
    cost_price = models.DecimalField(max_digits=12, decimal_places=2)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2)
    total_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Restock {self.quantity_added} of {self.product.name}"

    def save(self, *args, **kwargs):
        self.total_cost = (self.cost_price or Decimal("0")) * self.quantity_added
        super().save(*args, **kwargs)


class Expense(models.Model):
    EXPENSE_TYPES = [
        ("restock", "Restock / Inventory"),
        ("operating", "Operating"),
        ("other", "Other"),
    ]
    product = models.ForeignKey(
        Product, on_delete=models.SET_NULL, null=True, blank=True, related_name="expenses"
    )
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    type = models.CharField(max_length=20, choices=EXPENSE_TYPES, default="operating")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.description} - {self.amount}"


class Visit(models.Model):
    """A single page view on the customer-facing store, with device + location."""

    visitor_id = models.CharField(max_length=64, blank=True, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True, db_index=True)
    path = models.CharField(max_length=300, blank=True)
    device_type = models.CharField(max_length=16, blank=True)  # mobile/tablet/desktop
    browser = models.CharField(max_length=40, blank=True)
    os = models.CharField(max_length=40, blank=True)
    country = models.CharField(max_length=80, blank=True)
    region = models.CharField(max_length=80, blank=True)
    city = models.CharField(max_length=80, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    user_agent = models.CharField(max_length=400, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.device_type} from {self.city or '?'} @ {self.created_at:%Y-%m-%d %H:%M}"


class Receipt(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="receipt")
    receipt_number = models.CharField(max_length=30, unique=True, blank=True)
    generated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.receipt_number

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            self.receipt_number = "RCP-" + get_random_string(
                8, allowed_chars="ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
            )
        super().save(*args, **kwargs)
