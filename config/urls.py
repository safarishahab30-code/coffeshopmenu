from django.contrib import admin
from django.urls import path, include
from orders import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    # ۱. منوی مشتری (صفحه اصلی سایت)
    path('', views.home, name='home'),

    # ۲. پیشوند استاندارد تمام مسیرهای اپلیکیشن سفارشات و سبد خرید
    path('orders/', include('orders.urls', namespace='orders')),

    # ۳. میانبر مستقیم برای سبد خرید (جهت راحتی لینک‌ها)
    path('cart/', views.cart_detail, name='cart_shortcut'),

    # ۴. میانبر ورود پرسنل به داشبورد میزها
    path('tables/', views.tables_dashboard, name='tables_shortcut'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
