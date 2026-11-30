
from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Product, Order, OrderItem


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "price",
        "stock",
        "active",
        "image_preview",
    )
    list_filter = ("category", "active")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}

    readonly_fields = ("image_preview",)

    def image_preview(self, obj):
        image_url = ""

        if obj.image:
            image_url = obj.image.url
        elif obj.image_url:
            image_url = obj.image_url

        if image_url:
            return format_html(
                '<img src="{}" width="80" height="60" '
                'style="object-fit:contain;" />',
                image_url,
            )

        return "No image"

    image_preview.short_description = "Image Preview"


class ItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "email",
        "status",
        "payment_status",
        "created",
    )

    list_filter = ("status", "payment_status", "created")

    search_fields = ("name", "email", "razorpay_order_id", "razorpay_payment_id")
