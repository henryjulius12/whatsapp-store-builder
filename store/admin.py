from django.contrib import admin
from .models import Store, Category, Product


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "whatsapp_number", "created_at")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "store")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "store", "category", "price", "stock", "is_available")
    list_filter = ("is_available", "category")
    search_fields = ("name", "description")

# Register your models here.
