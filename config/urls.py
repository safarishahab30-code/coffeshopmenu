from django.contrib import admin
from django.urls import path, include
from orders import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('cart/', include('orders.urls', namespace='orders')),
    # میانبر مستقیم برای دسترسی سریع باریستا و صندوق‌دار:
    path('tables/', views.tables_dashboard, name='tables_shortcut'),
    path('orders/api/call-waiter/', views.call_waiter_api, name='call_waiter'),
    path('orders/api/active-calls/', views.active_waiter_calls_api, name='active_calls'),

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
