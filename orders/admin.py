from django.contrib import admin
from .models import MenuCategory, MenuItem, Order, OrderItem, HeroSlide

@admin.register(MenuCategory)
class MenuCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active')
    list_editable = ('is_active',)

@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'is_active', 'is_featured')
    list_filter = ('category', 'is_active', 'is_featured')
    list_editable = ('price', 'is_active', 'is_featured')

@admin.register(HeroSlide)
class HeroSlideAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_active')
    list_editable = ('is_active',)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'created_at')
from django.contrib import admin
from .models import CafeSettings

@admin.register(CafeSettings)
class CafeSettingsAdmin(admin.ModelAdmin):
    # جلوگیری از اضافه کردن بیش از یک رکورد (اختیاری ولی حرفه‌ای)
    def has_add_permission(self, request):
        if self.model.objects.exists():
            return False
        return super().has_add_permission(request)
