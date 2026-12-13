from django.contrib import admin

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


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "contact_person", "phone", "email")
    search_fields = ("name", "phone", "email")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "item_code", "category", "quantity", "selling_price", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("name", "item_code")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "customer", "status", "fulfillment_method", "total_amount", "created_at")
    list_filter = ("status", "fulfillment_method")
    search_fields = ("order_number", "customer__name")
    inlines = [OrderItemInline]


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "whatsapp_number", "email")
    search_fields = ("name", "whatsapp_number", "email")


admin.site.register(Restock)
admin.site.register(Expense)
admin.site.register(Receipt)

admin.site.site_header = "Arman Wellness Enterprise — Admin"
admin.site.site_title = "Arman Wellness Admin"
