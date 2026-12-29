
☕ Cafe Soore (کافه سوره) — Comprehensive Cafe Management & QR Ordering System
یک سامانه جامع و مدرن مبتنی بر Django برای مدیریت سفارش‌های کافه، ثبت سفارش سر میز با کیوآرکد (QR Code)، مدیریت آشپزخانه و پرسنل، صدور فاکتور حرارتی و گزارش‌گیری پیشرفته فروش.

🌟 ویژگی‌های کلیدی (Key Features)
۱. رابط مشتری و منوی تعاملی (Customer Experience)
منوی دیجیتال واکنش‌گرا (Responsive Digital Menu): دسته‌بندی اقلام (نوشیدنی‌های گرم، بار سرد، کیک و دسر) به همراه قیمت، توضیحات و تصاویر باکیفیت.
اسلایدر اختصاصی کافه (Hero Slider): معرفی پیشنهادات ویژه باریستا و رویدادهای روز.
سفارش‌گیری با کیوآرکد تفکیک‌شده به ازای هر میز (QR Code per Table): تولید خودکار بارکد برای میزهای ۱ تا ۸ و هدایت مستقیم به میز مربوطه.
سبد خرید بهینه (Session-based Cart): قابلیت ویرایش تعداد، حذف اقلام و محاسبه لحظه‌ای فاکتور نهایی.
۲. مدیریت سفارشات و آشپزخانه (Order & Kitchen Workflow)
چرخه حیات ۴ مرحله‌ای وضعیت سفارش:
جدید (New): سفارش بلافاصله پس از ثبت توسط مشتری ثبت و علامت‌گذاری می‌شود.
در حال آماده‌سازی (In Preparation): سفارش در اختیار بار/آشپزخانه قرار دارد.
آماده تحویل (Ready): اطلاع‌رسانی برای سرو روی میز.
تحویل‌شده و تسویه‌شده (Delivered/Closed): ثبت نهایی و خروج از صف پردازش جاری.
داشبورد میزها (Tables Dashboard): پایش وضعیت اشغال بودن میزها و سفارشات باز هر میز در یک نگاه.
۳. حسابداری، صدور فاکتور و گزارش‌گیری (Billing & Reports)
چاپ استاندارد فاکتور حرارتی (Thermal / POS Invoice Receipt): طراحی‌شده متناسب با استانداردهای پرینترهای حرارتی و خروجی مناسب چاپگر صندوق.
گزارش فروش روزانه و ماهانه: تفکیک درآمد، تعداد اقلام فروخته‌شده و ساعات اوج شلوغی کافه.
خروجی اکسل و پی‌دی‌اف (Export to XLSX / PDF): امکان بایگانی و استخراج داده‌های مالی برای حسابداری کافه.
🛠 فناوری‌ها و ابزارهای مورد استفاده (Tech Stack)

بخش	ابزارها و کتابخانه‌ها
Backend	Python 3.11+, Django 4.2+ / 5.x
Database	SQLite (محیط توسعه/لوکال) / PostgreSQL
Frontend	HTML5, Modern CSS3 (CSS Variables, Flexbox/Grid), JavaScript (Vanilla)
Typography & Icons	فونت استاندارد Vazirmatn، آیکون‌های FontAwesome 6
Testing	Pytest, Django Test Runner
Deployment & Utilities	WhiteNoise, Gunicorn, Liara Cloud Deployment (liara.json), QRcode Python Generator
📂 ساختار ماژولار پروژه (Directory Architecture)
text
coffeshopmenu/
├── config/                 # تنظیمات اصلی جنگو، روت‌ها و کانفیگ ASGI/WSGI
│   ├── settings.py
│   └── urls.py
├── orders/                 # اپلیکیشن اصلی مدیریت منو، سفارشات و فاکتور
│   ├── models.py           # مدل‌های Order, OrderItem, MenuItem, Table, HeroSlide
│   ├── views.py            # لاجیک پردازش سفارشات، سبد خرید و داشبورد میزها
│   ├── reports.py          # ماژول تولید گزارش‌های آماری و خروجی اکسل/PDF
│   ├── cart.py             # کلاس اختصاصی مدیریت Session-based Cart
│   └── admin.py            # پنل ادمین شخصی‌سازی‌شده کافه
├── static/                 # دارایی‌های استاتیک، استایل‌ها و اسکریپت‌ها
├── templates/              # قالب‌های Jinja/Django (منو، فاکتور، داشبورد)
├── media/                  # تصاویر بارگذاری‌شده اقلام منو و اسلایدها
├── manage.py
├── requirements.txt
└── README.md
🚀 راهنمای راه‌اندازی و اجرای لوکال (Installation & Run)
۱. کلون کردن مخزن
bash
git clone https://github.com/safarishahab30-code/coffeshopmenu.git
cd coffeshopmenu
۲. ساخت و فعال‌سازی محیط مجازی
bash
# ویندوز:
python -m venv .venv
.venv\Scripts\activate

# لینوکس / مک:
python3 -m venv .venv
source .venv/bin/activate
۳. نصب وابستگی‌ها
bash
pip install -r requirements.txt
۴. اجرای مایگریشن‌ها و آماده‌سازی پایگاه داده
bash
python manage.py migrate
python manage.py populate_menu     # اسکریپت بارگذاری اولیه منو (اختیاری)
۵. اجرای سرور توسعه
bash
python manage.py runserver
سپس مرورگر خود را باز کرده و به آدرس http://127.0.0.1:8000/ مراجعه کنید.

👨‍💻 توسعه‌دهنده (Author)
شهاب صفری — بک‌اند دولوپر پایتون / جنگو
گیت‌هاب: @safarishahab30-code
