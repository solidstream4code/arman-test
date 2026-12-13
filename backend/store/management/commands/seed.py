"""Seed the database with an admin user and sample store data.

Usage:
    python manage.py seed
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from store.models import (
    Category,
    Customer,
    Order,
    OrderItem,
    Product,
    Supplier,
)

User = get_user_model()


class Command(BaseCommand):
    help = "Seed the database with an admin user and sample data."

    def handle(self, *args, **options):
        # --- Admin user ---
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "nafisatabdulhakeem0808@gmail.com", "admin12345")
            self.stdout.write(self.style.SUCCESS("Created admin user (admin / admin12345)"))
        else:
            self.stdout.write("Admin user already exists.")

        if Product.objects.exists():
            self.stdout.write("Sample data already present; skipping.")
            return

        # --- Categories ---
        skincare = Category.objects.create(name="Skincare", description="Creams, serums and cleansers")
        wellness = Category.objects.create(name="Wellness", description="Supplements and health products")
        haircare = Category.objects.create(name="Haircare", description="Hair oils and treatments")

        # --- Supplier ---
        supplier = Supplier.objects.create(
            name="Glow Distributors",
            contact_person="Aisha Bello",
            phone="+2348030000000",
            email="supply@glow.example",
            address="Kano, Nigeria",
        )

        # --- Products ---
        products = [
            ("Vitamin C Brightening Serum", skincare, 30, "1500", "3500", 5),
            ("Hydrating Face Cream", skincare, 25, "1200", "2800", 5),
            ("Gentle Foaming Cleanser", skincare, 40, "900", "2000", 8),
            ("Immune Boost Multivitamin", wellness, 50, "2000", "4500", 10),
            ("Collagen Powder", wellness, 15, "3000", "6500", 4),
            ("Argan Hair Oil", haircare, 20, "1100", "2500", 5),
            ("Shea Butter Hair Mask", haircare, 12, "1400", "3000", 4),
        ]
        created = []
        for name, cat, qty, cost, sell, low in products:
            p = Product.objects.create(
                name=name,
                category=cat,
                supplier=supplier,
                description=f"High-quality {name.lower()} from Arman Wellness Enterprise.",
                quantity=qty,
                cost_price=Decimal(cost),
                selling_price=Decimal(sell),
                low_stock_level=low,
            )
            created.append(p)

        # --- A sample satisfied order so the dashboard isn't empty ---
        customer = Customer.objects.create(
            name="Fatima Yusuf",
            whatsapp_number="+2348011112222",
            email="fatima@example.com",
            location="Minna, Niger State",
        )
        order = Order.objects.create(
            customer=customer,
            fulfillment_method="pickup",
            status="satisfied",
            stock_reduced=True,
        )
        for p, qty in [(created[0], 2), (created[3], 1)]:
            OrderItem.objects.create(
                order=order,
                product=p,
                quantity=qty,
                unit_price=p.selling_price,
                cost_price_at_sale=p.cost_price,
            )
            p.quantity -= qty
            p.save(update_fields=["quantity"])
        order.recalc_total()
        order.save(update_fields=["total_amount"])

        self.stdout.write(self.style.SUCCESS("Seeded categories, supplier, products and a sample order."))
