from decimal import Decimal

from rest_framework import serializers

from .models import (
    Category,
    Customer,
    Expense,
    Order,
    OrderItem,
    Product,
    Receipt,
    Restock,
    Supplier,
)


class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "description", "product_count", "created_at", "updated_at"]

    def get_product_count(self, obj):
        return obj.products.filter(is_active=True).count()


class SupplierSerializer(serializers.ModelSerializer):
    product_count = serializers.SerializerMethodField()
    amount_owed = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = Supplier
        fields = [
            "id", "name", "contact_person", "phone", "email", "address",
            "product_count", "amount_owed", "created_at", "updated_at",
        ]

    def get_product_count(self, obj):
        return obj.products.filter(is_active=True).count()


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    profit_per_unit = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    is_out_of_stock = serializers.BooleanField(read_only=True)
    is_on_discount = serializers.BooleanField(read_only=True)
    current_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    discount_percent = serializers.IntegerField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "name", "category", "category_name", "supplier", "supplier_name",
            "description", "quantity", "cost_price", "selling_price", "discount_price",
            "low_stock_level", "image", "item_code", "is_active", "is_visible",
            "profit_per_unit", "is_low_stock", "is_out_of_stock", "is_on_discount",
            "current_price", "discount_percent", "created_at", "updated_at",
        ]
        # is_active and is_visible are managed via dedicated actions (archive /
        # restore / visibility toggle), never set directly on create/update —
        # otherwise multipart form posts (which omit the field) would wrongly
        # flip them (DRF treats a missing BooleanField in multipart data as False).
        read_only_fields = ["item_code", "is_active", "is_visible"]

    def validate_name(self, value):
        """Product names must be unique (case-insensitive). Archived products are
        ignored so a name freed up by archiving can be reused."""
        name = value.strip()
        qs = Product.objects.filter(name__iexact=name, is_active=True)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A product with this name already exists."
            )
        return name


class ProductDetailSerializer(ProductSerializer):
    """Adds aggregated sales / accounting metrics + history."""

    total_units_sold = serializers.IntegerField(read_only=True)
    total_revenue = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    total_profit = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    total_cost_value = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    total_expenses = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    restock_history = serializers.SerializerMethodField()
    sales_history = serializers.SerializerMethodField()

    class Meta(ProductSerializer.Meta):
        fields = ProductSerializer.Meta.fields + [
            "total_units_sold", "total_revenue", "total_profit", "total_cost_value",
            "total_expenses", "restock_history", "sales_history",
        ]

    def get_restock_history(self, obj):
        return RestockSerializer(obj.restocks.all()[:50], many=True).data

    def get_sales_history(self, obj):
        items = obj.order_items.filter(order__status="satisfied").select_related("order")[:50]
        return [
            {
                "order_number": it.order.order_number,
                "quantity": it.quantity,
                "unit_price": it.unit_price,
                "total_price": it.total_price,
                "profit": it.profit,
                "date": it.order.created_at,
            }
            for it in items
        ]


class RestockSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)

    class Meta:
        model = Restock
        fields = [
            "id", "product", "supplier", "supplier_name", "quantity_added",
            "cost_price", "selling_price", "total_cost", "note", "created_at",
        ]
        read_only_fields = ["total_cost"]


class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ["id", "product", "description", "amount", "type", "created_at"]


class CustomerSerializer(serializers.ModelSerializer):
    total_orders = serializers.IntegerField(read_only=True)
    total_spent = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    last_purchase_date = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Customer
        fields = [
            "id", "name", "whatsapp_number", "email", "location",
            "total_orders", "total_spent", "last_purchase_date",
            "created_at", "updated_at",
        ]


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    item_code = serializers.CharField(source="product.item_code", read_only=True)

    class Meta:
        model = OrderItem
        fields = [
            "id", "product", "product_name", "item_code", "quantity",
            "unit_price", "total_price", "profit",
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    customer_detail = CustomerSerializer(source="customer", read_only=True)
    has_receipt = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id", "order_number", "source", "customer", "customer_detail", "fulfillment_method",
            "delivery_address", "total_amount", "payment_proof", "status", "note",
            "stock_reduced", "items", "has_receipt", "created_at", "updated_at",
        ]
        read_only_fields = ["order_number", "total_amount", "stock_reduced", "source"]

    def get_has_receipt(self, obj):
        return hasattr(obj, "receipt")


class CheckoutItemSerializer(serializers.Serializer):
    product = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)


class CheckoutSerializer(serializers.Serializer):
    """Public checkout payload from the customer store."""

    name = serializers.CharField(max_length=150)
    whatsapp_number = serializers.CharField(max_length=40)
    email = serializers.EmailField(required=False, allow_blank=True)
    location = serializers.CharField(required=False, allow_blank=True)
    fulfillment_method = serializers.ChoiceField(choices=["pickup", "delivery"])
    delivery_address = serializers.CharField(required=False, allow_blank=True)
    note = serializers.CharField(required=False, allow_blank=True)
    payment_proof = serializers.FileField(
        required=True,
        error_messages={
            "required": "Payment proof is required to place an order.",
            "null": "Payment proof is required to place an order.",
            "empty": "Payment proof is required to place an order.",
        },
    )
    items = serializers.CharField(help_text="JSON list of {product, quantity}")

    def validate_payment_proof(self, value):
        if not value:
            raise serializers.ValidationError("Payment proof is required to place an order.")
        if value.size > 26214400:
            raise serializers.ValidationError("File too large. Maximum size is 25 MB.")
        allowed = ["image/jpeg", "image/png", "image/jpg", "application/pdf", "image/webp"]
        if getattr(value, "content_type", None) not in allowed:
            raise serializers.ValidationError("Only JPG, PNG, WEBP or PDF files are allowed.")
        return value

    def validate(self, data):
        if data["fulfillment_method"] == "delivery" and not data.get("delivery_address"):
            raise serializers.ValidationError(
                {"delivery_address": "Delivery address is required for delivery orders."}
            )
        return data


class ReceiptSerializer(serializers.ModelSerializer):
    order = OrderSerializer(read_only=True)

    class Meta:
        model = Receipt
        fields = ["id", "receipt_number", "generated_at", "order"]
