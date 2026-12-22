# orders/urls.py
from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    # سبد خرید
    path('', views.cart_detail, name='cart_detail'),
    path('add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('remove/<int:item_id>/', views.cart_remove, name='cart_remove'),
    
    # APIها و لندینگ میزها
    path('api/check-new-orders/', views.check_new_orders_api, name='check_new_orders_api'),
    path('table/<uuid:table_uuid>/', views.table_landing, name='table_landing'),

    # ثبت سفارش
    path('create/', views.order_create, name='order_create'),
    
    # داشبورد میزها و عملیات پرسنل
    path('dashboard/', views.tables_dashboard, name='tables_dashboard'),
    path('tables/check-orders/', views.check_new_orders, name='check_new_orders'),
    path('order/<int:order_id>/update-status/', views.update_order_status, name='update_order_status'),
    
    # ثبت رزرو میز توسط مشتری
    path('reserve/', views.reserve_table, name='reserve_table'),
    
    # APIهای فراخوانی گارسون و نوتیفیکیشن‌ها
    path('api/call-waiter/', views.call_waiter_api, name='call_waiter'),          # <-- این خط نام call_waiter گرفت
    path('api/call-waiter-api/', views.call_waiter_api, name='call_waiter_api'),  # سازگاری با کدهای قبلی
    path('api/active-calls/', views.active_waiter_calls_api, name='active_calls'),
    path('api/resolve-call/<int:call_id>/', views.resolve_waiter_call_api, name='resolve_call'),
    path('api/waiter-calls/live/', views.waiter_calls_live_api, name='waiter_calls_live_api'),
    path('api/waiter-calls/<int:call_id>/resolve/', views.resolve_waiter_call_api, name='resolve_waiter_call_api'),
    
    # فاکتور و گزارشات فروش
    path('order/<int:order_id>/invoice/', views.order_invoice, name='order_invoice'),
    path('reports/sales/', views.sales_report, name='sales_report'),
    path('reports/sales/excel/', views.export_sales_excel, name='export_sales_excel'),
]
