import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.conf import settings
from django.db import transaction
from django.db.models import Count, DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from rest_framework import status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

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
    SupplierLedger,
    Visit,
)
from .geo import geolocate_visit_async, get_client_ip, is_public_ip
from .notifications import notify_new_order
from .useragent import is_bot, parse_ua
from .serializers import (
    CategorySerializer,
    CheckoutSerializer,
    CustomerSerializer,
    ExpenseSerializer,
    OrderSerializer,
    ProductDetailSerializer,
    ProductSerializer,
    ReceiptSerializer,
    RestockSerializer,
    SupplierSerializer,
)

ZERO = Value(Decimal("0"), output_field=DecimalField(max_digits=14, decimal_places=2))


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        from django.contrib.auth import authenticate

        username = request.data.get("username")
        password = request.data.get("password")
        user = authenticate(username=username, password=password)
        if not user or not user.is_staff:
            return Response(
                {"detail": "Invalid credentials or not an admin account."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "user": {"id": user.id, "username": user.username, "email": user.email},
            }
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({"detail": "Logged out."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        u = request.user
        return Response({"id": u.id, "username": u.username, "email": u.email})


class AccountView(APIView):
    """Let the logged-in admin update their username, email and password.
    The current password is always required to make any change."""

    permission_classes = [IsAuthenticated]

    def patch(self, request):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError as DjangoValidationError

        user = request.user
        current_password = request.data.get("current_password") or ""
        username = (request.data.get("username") or "").strip()
        email = request.data.get("email")
        new_password = request.data.get("new_password") or ""

        if not user.check_password(current_password):
            return Response(
                {"current_password": "Current password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        User = get_user_model()
        if username and username != user.username:
            if User.objects.filter(username__iexact=username).exclude(pk=user.pk).exists():
                return Response(
                    {"username": "That username is already taken."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            user.username = username

        if email is not None:
            user.email = email

        if new_password:
            try:
                validate_password(new_password, user)
            except DjangoValidationError as e:
                return Response(
                    {"new_password": list(e.messages)}, status=status.HTTP_400_BAD_REQUEST
                )
            user.set_password(new_password)

        user.save()
        # Token auth is not tied to the password, so the existing token stays valid.
        return Response(
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "detail": "Account updated.",
            }
        )


# ---------------------------------------------------------------------------
# Store configuration (public) — branding, bank accounts, pickup/delivery notes
# ---------------------------------------------------------------------------
@api_view(["GET"])
@permission_classes([AllowAny])
def store_config(request):
    return Response(settings.STORE_CONFIG)


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated()]


# ---------------------------------------------------------------------------
# Suppliers (admin only)
# ---------------------------------------------------------------------------
class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=["get", "post"], url_path="ledger")
    def ledger(self, request, pk=None):
        """GET the supplier's debt ledger + current balance; POST to add an entry
        (entry_type=debt|payment, amount, optional note)."""
        supplier = self.get_object()
        if request.method == "POST":
            entry_type = request.data.get("entry_type")
            if entry_type not in ("debt", "payment"):
                return Response(
                    {"detail": "entry_type must be 'debt' or 'payment'."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                amount = Decimal(str(request.data.get("amount")))
            except (TypeError, ValueError, InvalidOperation):
                return Response({"detail": "Invalid amount."}, status=status.HTTP_400_BAD_REQUEST)
            if amount <= 0:
                return Response(
                    {"detail": "Amount must be greater than zero."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            SupplierLedger.objects.create(
                supplier=supplier,
                entry_type=entry_type,
                amount=amount,
                note=(request.data.get("note") or "")[:255],
            )

        entries = supplier.ledger.all()[:100]
        return Response(
            {
                "amount_owed": supplier.amount_owed,
                "entries": [
                    {
                        "id": e.id,
                        "entry_type": e.entry_type,
                        "amount": e.amount,
                        "note": e.note,
                        "created_at": e.created_at,
                    }
                    for e in entries
                ],
            }
        )


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------
class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve", "search"):
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ProductDetailSerializer
        return ProductSerializer

    def get_queryset(self):
        qs = Product.objects.select_related("category", "supplier")
        is_admin = bool(self.request.user and self.request.user.is_authenticated)
        params = self.request.query_params

        if self.action in ("list", "search"):
            # Lists default to active + visible for EVERYONE — including an admin
            # who happens to be browsing the store (the store never sends the
            # include_* flags, so a logged-in admin still sees the customer view).
            # The admin Products/Stock pages opt in to archived/hidden explicitly.
            if not (is_admin and params.get("include_inactive")):
                qs = qs.filter(is_active=True)
            if not (is_admin and params.get("include_hidden")):
                qs = qs.filter(is_visible=True)
        elif not is_admin:
            # Public detail lookups only reach active + visible products.
            qs = qs.filter(is_active=True, is_visible=True)
        # Admin detail actions (retrieve/update/visibility/restore/restock) stay
        # unfiltered so hidden/archived products can still be managed by id.

        category = params.get("category")
        if category:
            qs = qs.filter(category_id=category)
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(description__icontains=search)
                | Q(item_code__icontains=search)
            )
        return qs

    def destroy(self, request, *args, **kwargs):
        """Soft delete: always archive instead of removing the row, so the
        product stays in the archive and can be restored later."""
        product = self.get_object()
        product.is_active = False
        product.save(update_fields=["is_active"])
        return Response(
            {"detail": "Product archived. You can restore it from the archive."},
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def visibility(self, request, pk=None):
        """Show/hide a product on the customer store. Pass {"is_visible": true/false}
        to set it, or omit to toggle."""
        product = self.get_object()
        val = request.data.get("is_visible")
        product.is_visible = bool(val) if val is not None else not product.is_visible
        product.save(update_fields=["is_visible"])
        return Response(
            {
                "detail": "Product is now " + ("visible" if product.is_visible else "hidden") + ".",
                "product": ProductSerializer(product, context={"request": request}).data,
            }
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def restore(self, request, pk=None):
        """Un-archive a soft-deleted product so it shows in the store again."""
        product = self.get_object()
        product.is_active = True
        product.save(update_fields=["is_active"])
        return Response(
            {
                "detail": "Product restored.",
                "product": ProductSerializer(product, context={"request": request}).data,
            }
        )

    @action(detail=False, methods=["post"], url_path="bulk-discount",
            permission_classes=[IsAuthenticated])
    def bulk_discount(self, request):
        """Apply one discount percentage to every active product at once.
        Pass {"percent": 15} to set 15% off across the store, or {"percent": 0}
        to clear all discounts. Each product's discount_price is derived from its
        own selling_price, so different-priced items stay proportionally discounted.
        """
        try:
            percent = Decimal(str(request.data.get("percent")))
        except (TypeError, ValueError, InvalidOperation):
            return Response(
                {"detail": "percent must be a number between 0 and 99."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if percent < 0 or percent >= 100:
            return Response(
                {"detail": "percent must be between 0 and 99."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        products = list(Product.objects.filter(is_active=True))
        if percent == 0:
            # Clear every discount.
            for p in products:
                p.discount_price = Decimal("0")
        else:
            factor = (Decimal("100") - percent) / Decimal("100")
            for p in products:
                p.discount_price = (p.selling_price * factor).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
        Product.objects.bulk_update(products, ["discount_price"])

        verb = "cleared" if percent == 0 else f"set to {percent:g}%"
        return Response(
            {
                "detail": f"Discount {verb} on {len(products)} product(s).",
                "count": len(products),
                "percent": float(percent),
            }
        )

    @action(detail=False, methods=["get"])
    def search(self, request):
        qs = self.get_queryset()
        page = self.paginate_queryset(qs)
        serializer = ProductSerializer(page, many=True, context={"request": request})
        return self.get_paginated_response(serializer.data)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def restock(self, request, pk=None):
        """Restock workflow: add quantity, update selling price for all units,
        record the restock event, and log the batch cost as an inventory expense."""
        product = self.get_object()
        data = request.data
        try:
            quantity = int(data.get("quantity_added"))
            cost_price = Decimal(str(data.get("cost_price")))
            selling_price = Decimal(str(data.get("selling_price")))
        except (TypeError, ValueError):
            return Response(
                {"detail": "quantity_added, cost_price and selling_price are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if quantity <= 0:
            return Response(
                {"detail": "Quantity must be greater than zero."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        supplier_id = data.get("supplier") or None
        note = data.get("note", "")

        with transaction.atomic():
            restock = Restock.objects.create(
                product=product,
                supplier_id=supplier_id,
                quantity_added=quantity,
                cost_price=cost_price,
                selling_price=selling_price,
                note=note,
            )
            # Add the new quantity. Update the selling price for ALL units of this
            # product (per business rule). The cost price of existing stock is NOT
            # changed; the batch cost is captured on the Restock record instead.
            product.quantity = F("quantity") + quantity
            product.selling_price = selling_price
            product.save(update_fields=["quantity", "selling_price"])
            product.refresh_from_db()

            # Record the restock spend as an inventory expense (cost of goods).
            Expense.objects.create(
                product=product,
                description=f"Restock {quantity} x {product.name} (batch cost {cost_price})",
                amount=restock.total_cost,
                type="restock",
            )

        return Response(
            {
                "detail": "Restock recorded.",
                "restock": RestockSerializer(restock).data,
                "product": ProductSerializer(product, context={"request": request}).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get"], url_path="restock-history",
            permission_classes=[IsAuthenticated])
    def restock_history(self, request, pk=None):
        product = self.get_object()
        return Response(RestockSerializer(product.restocks.all(), many=True).data)


# ---------------------------------------------------------------------------
# Customers (admin only)
# ---------------------------------------------------------------------------
class CustomerViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Customer.objects.all()
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(email__icontains=search)
                | Q(whatsapp_number__icontains=search)
            )
        start, end, _key, _label = _date_window(self.request)
        qs = _apply_window(qs, start, end)
        return qs

    @action(detail=True, methods=["get"])
    def orders(self, request, pk=None):
        customer = self.get_object()
        return Response(
            OrderSerializer(customer.orders.all(), many=True, context={"request": request}).data
        )


# ---------------------------------------------------------------------------
# Expenses (admin only)
# ---------------------------------------------------------------------------
class ExpenseViewSet(viewsets.ModelViewSet):
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer
    permission_classes = [IsAuthenticated]


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------
def _apply_stock_change(order, *, reduce):
    """Reduce or restore stock for every item in an order. Validates availability
    when reducing. Returns (ok, error_message)."""
    if reduce:
        for item in order.items.select_related("product"):
            if item.product.quantity < item.quantity:
                return False, (
                    f"Not enough stock for {item.product.name} "
                    f"(need {item.quantity}, have {item.product.quantity})."
                )
        for item in order.items.select_related("product"):
            Product.objects.filter(pk=item.product_id).update(
                quantity=F("quantity") - item.quantity
            )
    else:
        for item in order.items.select_related("product"):
            Product.objects.filter(pk=item.product_id).update(
                quantity=F("quantity") + item.quantity
            )
    return True, None


class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Order.objects.select_related("customer").prefetch_related("items__product")
        status_param = self.request.query_params.get("status")
        if status_param:
            qs = qs.filter(status=status_param)
        fulfillment = self.request.query_params.get("fulfillment_method")
        if fulfillment:
            qs = qs.filter(fulfillment_method=fulfillment)
        source = self.request.query_params.get("source")
        if source:
            qs = qs.filter(source=source)
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(order_number__icontains=search)
                | Q(customer__name__icontains=search)
                | Q(customer__whatsapp_number__icontains=search)
            )
        start, end, _key, _label = _date_window(self.request)
        qs = _apply_window(qs, start, end)
        return qs

    @action(detail=False, methods=["post"], url_path="admin-sale")
    def admin_sale(self, request):
        """Register an in-store (offline) sale: deduct stock immediately, mark it
        satisfied so it counts in sales/profit, and generate a receipt."""
        items = request.data.get("items") or []
        if not items:
            return Response(
                {"detail": "Add at least one product to the sale."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        resolved = []
        for line in items:
            try:
                product = Product.objects.get(pk=line["product"], is_active=True)
            except (Product.DoesNotExist, KeyError, TypeError):
                return Response(
                    {"detail": f"Product {line.get('product')} not found."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            qty = int(line.get("quantity") or 0)
            if qty < 1:
                return Response(
                    {"detail": "Quantity must be at least 1."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if qty > product.quantity:
                return Response(
                    {"detail": f"Only {product.quantity} of {product.name} in stock."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            resolved.append((product, qty))

        name = (request.data.get("customer_name") or "").strip()
        phone = (request.data.get("customer_whatsapp") or "").strip()
        note = (request.data.get("note") or "").strip()

        with transaction.atomic():
            if phone:
                customer, _ = Customer.objects.get_or_create(
                    whatsapp_number=phone, defaults={"name": name or "Customer"}
                )
                if name:
                    customer.name = name
                    customer.save(update_fields=["name"])
            else:
                customer, _ = Customer.objects.get_or_create(
                    whatsapp_number="walk-in", defaults={"name": "Walk-in Customer"}
                )
                if name and not note:
                    note = f"Customer: {name}"

            order = Order.objects.create(
                customer=customer,
                fulfillment_method="pickup",
                status="satisfied",
                source="in_store",
                stock_reduced=True,
                note=note,
            )
            for product, qty in resolved:
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=qty,
                    unit_price=product.current_price,  # discount price if on sale
                    cost_price_at_sale=product.cost_price,
                )
                Product.objects.filter(pk=product.id).update(quantity=F("quantity") - qty)
            order.recalc_total()
            order.save(update_fields=["total_amount"])
            Receipt.objects.get_or_create(order=order)

        return Response(
            OrderSerializer(order, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["get"])
    def satisfied(self, request):
        qs = self.get_queryset().filter(status="satisfied")
        return Response(OrderSerializer(qs, many=True, context={"request": request}).data)

    @action(detail=False, methods=["get"])
    def pickup(self, request):
        qs = self.get_queryset().filter(fulfillment_method="pickup")
        return Response(OrderSerializer(qs, many=True, context={"request": request}).data)

    @action(detail=False, methods=["get"])
    def delivery(self, request):
        qs = self.get_queryset().filter(fulfillment_method="delivery")
        return Response(OrderSerializer(qs, many=True, context={"request": request}).data)

    @action(detail=True, methods=["patch"])
    def status(self, request, pk=None):
        """Update an order's status, applying stock side-effects.

        Stock is reduced when an order becomes `confirmed` (business rule), and
        restored if a stock-reduced order moves to cancelled/refunded.
        """
        order = self.get_object()
        new_status = request.data.get("status")
        valid = dict(Order.STATUS_CHOICES)
        if new_status not in valid:
            return Response(
                {"detail": f"Invalid status. Choose from: {', '.join(valid)}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reduce_states = {"confirmed", "satisfied"}
        restore_states = {"cancelled", "refunded", "pending", "payment_uploaded"}

        with transaction.atomic():
            # Moving INTO a stock-reduced state for the first time -> deduct.
            if new_status in reduce_states and not order.stock_reduced:
                ok, err = _apply_stock_change(order, reduce=True)
                if not ok:
                    return Response({"detail": err}, status=status.HTTP_400_BAD_REQUEST)
                order.stock_reduced = True
            # Moving back OUT of a reduced state -> restore.
            elif new_status in restore_states and order.stock_reduced:
                _apply_stock_change(order, reduce=False)
                order.stock_reduced = False

            order.status = new_status
            order.save(update_fields=["status", "stock_reduced", "updated_at"])

        return Response(OrderSerializer(order, context={"request": request}).data)

    @action(detail=True, methods=["patch"], url_path="generate-receipt")
    def generate_receipt(self, request, pk=None):
        order = self.get_object()
        if order.status not in ("confirmed", "satisfied"):
            return Response(
                {"detail": "Receipts can be generated once payment is confirmed."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        receipt, _ = Receipt.objects.get_or_create(order=order)
        receipt.save()  # refresh generated_at
        return Response(ReceiptSerializer(receipt).data)

    @action(detail=True, methods=["get"])
    def receipt(self, request, pk=None):
        order = self.get_object()
        receipt, _ = Receipt.objects.get_or_create(order=order)
        data = ReceiptSerializer(receipt).data
        data["store"] = settings.STORE_CONFIG
        return Response(data)


# ---------------------------------------------------------------------------
# Public checkout
# ---------------------------------------------------------------------------
class CheckoutView(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vd = serializer.validated_data

        try:
            items = json.loads(vd["items"])
        except (json.JSONDecodeError, TypeError):
            return Response({"items": "Invalid items payload."}, status=400)
        if not items:
            return Response({"items": "Cart is empty."}, status=400)

        # Validate every line against current stock before creating anything.
        resolved = []
        for line in items:
            # Malformed lines (not an object, missing keys, non-numeric quantity)
            # are bad input -> 400 with a message, never a 500.
            try:
                product_id = line["product"]
                qty = int(line["quantity"])
            except (KeyError, TypeError, ValueError):
                return Response(
                    {"items": "Each item needs a product id and a whole-number quantity."},
                    status=400,
                )
            try:
                product = Product.objects.get(pk=product_id, is_active=True)
            except (Product.DoesNotExist, ValueError, TypeError):
                return Response(
                    {"items": f"Product {product_id} not found."}, status=400
                )
            if qty < 1:
                return Response({"items": "Quantity must be at least 1."}, status=400)
            if qty > product.quantity:
                return Response(
                    {"items": f"Only {product.quantity} of {product.name} available."},
                    status=400,
                )
            resolved.append((product, qty))

        # Find or create the customer (matched by WhatsApp number).
        customer, _ = Customer.objects.get_or_create(
            whatsapp_number=vd["whatsapp_number"].strip(),
            defaults={
                "name": vd["name"],
                "email": vd.get("email", ""),
                "location": vd.get("location", ""),
            },
        )
        # Keep latest contact details.
        customer.name = vd["name"]
        if vd.get("email"):
            customer.email = vd["email"]
        if vd.get("location"):
            customer.location = vd["location"]
        customer.save()

        order = Order.objects.create(
            customer=customer,
            fulfillment_method=vd["fulfillment_method"],
            delivery_address=vd.get("delivery_address", ""),
            note=vd.get("note", ""),
            payment_proof=vd.get("payment_proof"),
            # If proof was uploaded we mark it; otherwise it stays pending.
            status="payment_uploaded" if vd.get("payment_proof") else "pending",
        )
        for product, qty in resolved:
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=qty,
                unit_price=product.current_price,  # discount price if on sale
                cost_price_at_sale=product.cost_price,
            )
        order.recalc_total()
        order.save(update_fields=["total_amount"])

        # Notify the vendor on WhatsApp (best-effort, runs in a background
        # thread; no-op unless WHATSAPP_ENABLED + credentials are configured).
        notify_new_order(order)

        return Response(
            {
                "detail": "Order placed successfully.",
                "order_number": order.order_number,
                "order": OrderSerializer(order, context={"request": request}).data,
            },
            status=status.HTTP_201_CREATED,
        )


# ---------------------------------------------------------------------------
# Dashboard, analytics & time-range filtering
# ---------------------------------------------------------------------------
def _date_window(request):
    """Resolve a (start, end, key, label) window from query params:
    range=today|week|month|year|all|custom  (+ start=YYYY-MM-DD&end=YYYY-MM-DD)."""
    from datetime import datetime, time, timedelta

    from django.utils import timezone

    key = (request.query_params.get("range") or "all").lower()
    now = timezone.now()
    tz = timezone.get_current_timezone()
    start = end = None
    label = "All time"

    def day_start(dt):
        return dt.replace(hour=0, minute=0, second=0, microsecond=0)

    if key == "today":
        start, end, label = day_start(now), now, "Today"
    elif key == "week":
        start, end, label = day_start(now - timedelta(days=now.weekday())), now, "This week"
    elif key == "month":
        start, end, label = day_start(now).replace(day=1), now, "This month"
    elif key == "year":
        start, end, label = day_start(now).replace(month=1, day=1), now, "This year"
    elif key == "custom":
        s, e = request.query_params.get("start"), request.query_params.get("end")
        try:
            if s:
                start = timezone.make_aware(
                    datetime.combine(datetime.strptime(s, "%Y-%m-%d").date(), time.min), tz
                )
            if e:
                end = timezone.make_aware(
                    datetime.combine(datetime.strptime(e, "%Y-%m-%d").date(), time.max), tz
                )
            label = f"{s or '…'} → {e or '…'}"
        except ValueError:
            start = end = None
            key = "all"
    else:
        key = "all"
    return start, end, key, label


def _apply_window(qs, start, end, field="created_at"):
    if start:
        qs = qs.filter(**{f"{field}__gte": start})
    if end:
        qs = qs.filter(**{f"{field}__lte": end})
    return qs


class TrackView(APIView):
    """Public endpoint the storefront calls on each page view."""

    permission_classes = [AllowAny]

    def post(self, request):
        ua = request.META.get("HTTP_USER_AGENT", "")[:400]
        if is_bot(ua):
            return Response(status=status.HTTP_204_NO_CONTENT)
        ip = get_client_ip(request)
        device, browser, os_name = parse_ua(ua)
        visit = Visit.objects.create(
            visitor_id=(request.data.get("visitor_id") or "")[:64],
            ip_address=ip if ip else None,
            path=(request.data.get("path") or "")[:300],
            device_type=device,
            browser=browser,
            os=os_name,
            user_agent=ua,
        )
        if ip and is_public_ip(ip):
            geolocate_visit_async(visit.id, ip)
        return Response({"ok": True}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def visitor_stats(request):
    start, end, range_key, range_label = _date_window(request)
    qs = _apply_window(Visit.objects.all(), start, end)

    def by(field, limit=None):
        q = qs.exclude(**{field: ""}).values(field).annotate(count=Count("id")).order_by("-count")
        return list(q[:limit] if limit else q)

    unique_visitors = qs.exclude(visitor_id="").values("visitor_id").distinct().count()

    map_points = [
        {
            "city": r["city"],
            "country": r["country"],
            "lat": float(r["latitude"]),
            "lon": float(r["longitude"]),
            "count": r["count"],
        }
        for r in qs.filter(latitude__isnull=False)
        .values("city", "country", "latitude", "longitude")
        .annotate(count=Count("id"))
        .order_by("-count")[:300]
    ]

    return Response(
        {
            "range": {"key": range_key, "label": range_label, "start": start, "end": end},
            "total_views": qs.count(),
            "unique_visitors": unique_visitors,
            "devices": by("device_type"),
            "browsers": by("browser", 6),
            "os": by("os", 6),
            "top_locations": list(
                qs.exclude(city="")
                .values("city", "country")
                .annotate(count=Count("id"))
                .order_by("-count")[:10]
            ),
            "top_pages": by("path", 8),
            "map_points": map_points,
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def stock_movement(request):
    """Per-product stock movement (units sold / restocked) in the selected period,
    plus current inventory totals (which are always 'now')."""
    start, end, range_key, range_label = _date_window(request)

    sold = (
        _apply_window(
            OrderItem.objects.filter(order__status="satisfied"),
            start,
            end,
            field="order__created_at",
        )
        .values("product")
        .annotate(qty=Sum("quantity"))
    )
    sold_map = {r["product"]: r["qty"] for r in sold}

    restock_qs = _apply_window(Restock.objects.all(), start, end)
    restocked = restock_qs.values("product").annotate(qty=Sum("quantity_added"))
    restock_map = {r["product"]: r["qty"] for r in restocked}

    per_product = {}
    for pid in set(sold_map) | set(restock_map):
        per_product[str(pid)] = {
            "sold": sold_map.get(pid, 0),
            "restocked": restock_map.get(pid, 0),
        }

    active_products = Product.objects.filter(is_active=True)
    inventory_value = active_products.aggregate(
        t=Coalesce(
            Sum(
                F("quantity") * F("selling_price"),
                output_field=DecimalField(max_digits=16, decimal_places=2),
            ),
            ZERO,
        )
    )["t"]

    return Response(
        {
            "range": {"key": range_key, "label": range_label, "start": start, "end": end},
            "units_sold": sum(sold_map.values()),
            "units_restocked": sum(restock_map.values()),
            "restock_cost": restock_qs.aggregate(t=Coalesce(Sum("total_cost"), ZERO))["t"],
            "inventory_value": inventory_value,
            "per_product": per_product,
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard_summary(request):
    start, end, range_key, range_label = _date_window(request)

    # --- Flow metrics: filtered to the selected period ---
    satisfied = _apply_window(Order.objects.filter(status="satisfied"), start, end)
    satisfied_items = _apply_window(
        OrderItem.objects.filter(order__status="satisfied"), start, end, field="order__created_at"
    )
    expenses_qs = _apply_window(Expense.objects.all(), start, end)
    orders_period = _apply_window(Order.objects.all(), start, end)

    total_sales = satisfied.aggregate(t=Coalesce(Sum("total_amount"), ZERO))["t"]
    total_cost_of_goods = satisfied_items.aggregate(
        t=Coalesce(Sum(F("cost_price_at_sale") * F("quantity"),
                       output_field=DecimalField(max_digits=14, decimal_places=2)), ZERO)
    )["t"]
    total_expenses = expenses_qs.aggregate(t=Coalesce(Sum("amount"), ZERO))["t"]
    # Restock expenses are inventory cost, already captured as COGS at sale time.
    # Operating profit = sales - cost of goods sold - non-restock expenses.
    operating_expenses = expenses_qs.exclude(type="restock").aggregate(
        t=Coalesce(Sum("amount"), ZERO)
    )["t"]
    total_profit = total_sales - total_cost_of_goods - operating_expenses
    items_sold = satisfied_items.aggregate(t=Coalesce(Sum("quantity"), Value(0)))["t"]
    new_customers = _apply_window(Customer.objects.all(), start, end).count()

    # --- Snapshot metrics: always "now" (inventory doesn't depend on a date range) ---
    active_products = Product.objects.filter(is_active=True)
    total_quantity = active_products.aggregate(t=Coalesce(Sum("quantity"), Value(0)))["t"]
    low_stock = active_products.filter(quantity__lte=F("low_stock_level"))
    stock_retail_value = active_products.aggregate(
        t=Coalesce(
            Sum(
                F("quantity") * F("selling_price"),
                output_field=DecimalField(max_digits=16, decimal_places=2),
            ),
            ZERO,
        )
    )["t"]

    recent_orders = orders_period.select_related("customer")[:10]
    recent_sales = satisfied.select_related("customer")[:10]

    return Response(
        {
            "range": {"key": range_key, "label": range_label, "start": start, "end": end},
            # period metrics
            "total_sales": total_sales,
            "total_profit": total_profit,
            "total_cost_of_goods": total_cost_of_goods,
            "total_expenses": total_expenses,
            "operating_expenses": operating_expenses,
            "items_sold": items_sold,
            "new_customers": new_customers,
            "orders_total": orders_period.count(),
            "pending_orders": orders_period.filter(
                status__in=["pending", "payment_uploaded"]
            ).count(),
            "confirmed_orders": orders_period.filter(status="confirmed").count(),
            "satisfied_orders": satisfied.count(),
            "cancelled_orders": orders_period.filter(status="cancelled").count(),
            "refunded_orders": orders_period.filter(status="refunded").count(),
            # current snapshot (inventory)
            "total_stock_retail_value": stock_retail_value,
            "total_products": active_products.count(),
            "total_quantity": total_quantity,
            "low_stock_count": low_stock.count(),
            "low_stock_products": ProductSerializer(
                low_stock[:10], many=True, context={"request": request}
            ).data,
            "recent_orders": OrderSerializer(
                recent_orders, many=True, context={"request": request}
            ).data,
            "recent_sales": OrderSerializer(
                recent_sales, many=True, context={"request": request}
            ).data,
        }
    )
