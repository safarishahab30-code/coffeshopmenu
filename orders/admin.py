from django.contrib import admin
from .models import MenuCategory, MenuItem, Order, OrderItem


@admin.register(MenuCategory)
class MenuCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'sort_order', 'is_active']
    list_editable = ['sort_order', 'is_active']
    search_fields = ['name']


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    # استفاده از is_active به جای is_available
    list_display = ['name', 'category', 'price', 'is_active', 'sort_order']
    list_filter = ['category', 'is_active']
    list_editable = ['price', 'is_active', 'sort_order']
    search_fields = ['name', 'description']


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    raw_id_fields = ['menu_item']
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "is_featured", "is_available", "is_active", "sort_order")
    list_filter = ("category", "is_featured", "is_available", "is_active")
    list_editable = ("price", "is_featured", "is_available", "is_active", "sort_order")
    search_fields = ['first_name', 'last_name', 'phone', 'address']
    inlines = [OrderItemInline]
from .models import MenuCategory, MenuItem, Order, OrderItem, HeroSlide

@admin.register(HeroSlide)
class HeroSlideAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'is_active', 'created_at')
