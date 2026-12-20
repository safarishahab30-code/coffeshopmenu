from django.contrib import admin
from django.urls import path, include
from orders import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    # مسیر ریشه مستقیم به جای صفحه خانگی یا لاگین، می‌رود روی پنل میزها:
    path('', views.tables_dashboard, name='home'),
    path('tables/', views.tables_dashboard, name='tables_shortcut'),
    path('cart/', include('orders.urls', namespace='orders')),
    path('orders/api/call-waiter/', views.call_waiter_api, name='call_waiter'),
    path('orders/api/active-calls/', views.active_waiter_calls_api, name='active_calls'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
