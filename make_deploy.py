import os
import zipfile

# مسیر پوشه فعلی پروژه (جایی که همین فایل make_deploy.py قرار دارد)
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# نام و مسیر فایل خروجی دقیقاً داخل خود پوشه پروژه
ZIP_FILENAME = "cafesoore_deploy.zip"
OUTPUT_ZIP = os.path.join(PROJECT_DIR, ZIP_FILENAME)

EXCLUDE_DIRS = {
    '.git', '.vscode', '.idea', '__pycache__', 
    'venv', '.venv', 'env', '.pytest_cache'
}
EXCLUDE_EXTS = {'.pyc', '.pyo', '.pyd', '.sqlite3-journal'}

print(f"Starting clean deployment package inside: {PROJECT_DIR}")

with zipfile.ZipFile(OUTPUT_ZIP, 'w', zipfile.ZIP_DEFLATED) as zip_out:
    for root, dirs, files in os.walk(PROJECT_DIR):
        # حذف پوشه‌های اضافه از پیمایش
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        
        for file in files:
            # جلوگیری از زیپ کردن خود فایل زیپ خروجی و سایر زیپ‌ها
            if file.endswith('.zip') or file == ZIP_FILENAME:
                continue
                
            ext = os.path.splitext(file)[1].lower()
            if ext in EXCLUDE_EXTS:
                continue
            
            # فایل‌های سیستمی موقت نادیده گرفته شوند اما .env باقی بماند
            if file in {'.DS_Store', 'Thumbs.db'}:
                continue
            
            full_path = os.path.join(root, file)
            # ساخت مسیر نسبی داخل زیپ با اسلش استاندارد لینوکسی
            arcname = os.path.relpath(full_path, PROJECT_DIR).replace('\\', '/')
            
            # ذخیره با انکودینگ استاندارد UTF-8
            zinfo = zipfile.ZipInfo(arcname)
            zinfo.flag_bits |= 0x800  # فلگ UTF-8 برای سازگاری کامل در سرور لینوکس لیارا
            with open(full_path, 'rb') as f:
                zip_out.writestr(zinfo, f.read())

print(f"\nDeployment ZIP successfully created at:\n{OUTPUT_ZIP}")
