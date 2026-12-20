import os
import sys
import threading
import webview
import django

# تنظیمات جنگو
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.core.management import call_command

# اجرای خودکار سرور جنگو در پس‌زمینه (بدون ترمینال)
def run_django():
    call_command('runserver', '127.0.0.1:8000', '--noreload')

t = threading.Thread(target=run_django)
t.daemon = True
t.start()

# باز کردن یک پنجره دسکتاپ اختصاصی متصل به لوکال هاست
if __name__ == '__main__':
    webview.create_window('سیستم مدیریت کافه', 'http://127.0.0.1:8000/tables/', width=1200, height=800)
    webview.start()
