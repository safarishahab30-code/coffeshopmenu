import os
import sys
import threading
import time
import webbrowser
import django
from django.core.management import call_command

def run_django():
    # تنظیم متغیر محیطی جنگو
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    django.setup()
    # اجرای سرور روی پورت استاندارد بدون ریلود خودکار
    call_command('runserver', '127.0.0.1:8000', '--noreload', '--nostatic')

if __name__ == '__main__':
    # ۱. روشن کردن سرور جنگو در یک ترد جداگانه (Background Thread)
    t = threading.Thread(target=run_django)
    t.daemon = True
    t.start()

    # ۲. کمی صبر برای بالا آمدن سرور
    time.sleep(2)

    # ۳. باز کردن خودکار مرورگر پیش‌فرض سیستم روی پنل کافه
    webserver_url = 'http://127.0.0.1:8000/tables/'
    webbrowser.open(webserver_url)

    # ۴. نگه داشتن برنامه تا کافه‌دار آن را ببندد
    print("Cafe Server is running... Close this window to exit.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        sys.exit(0)
