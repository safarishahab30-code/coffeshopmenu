from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from orders import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),

    # مسیرهای اصلی برنامهٔ سفارش
    path("orders/", include("orders.urls", namespace="orders")),

    # سازگاری با مسیرهای قدیمی تست‌ها و لینک‌های /cart/...
    path("cart/", include(("orders.urls", "orders"), namespace="cart")),

    path("tables/", views.tables_dashboard, name="tables_shortcut"),
    path("call-waiter/", views.call_waiter_api, name="call_waiter"),
]

# سرو فایل‌های media
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    urlpatterns += [
        re_path(
            r"^media/(?P<path>.*)$",
            serve,
            {"document_root": settings.MEDIA_ROOT},
        ),
    ]
