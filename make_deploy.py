import os
import zipfile

PROJECT_DIR = r"C:\projects\cafemenu"
OUTPUT_ZIP = r"C:\projects\cafesoore_deploy.zip"

EXCLUDE_DIRS = {
    '.git', '.vscode', '.idea', '__pycache__', 
    'venv', '.venv', 'env', '.pytest_cache'
}
EXCLUDE_EXTS = {'.pyc', '.pyo', '.pyd', '.sqlite3-journal'}

print("Starting clean deployment package...")

with zipfile.ZipFile(OUTPUT_ZIP, 'w', zipfile.ZIP_DEFLATED) as zip_out:
    for root, dirs, files in os.walk(PROJECT_DIR):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext in EXCLUDE_EXTS or file.endswith('.zip') or file.startswith('.'):
                continue
            
            full_path = os.path.join(root, file)
            # مسیر نسبی داخل زیپ با اسلش لینوکسی
            arcname = os.path.relpath(full_path, PROJECT_DIR).replace('\\', '/')
            
            # ذخیره با انکودینگ UTF-8 استاندارد
            zinfo = zipfile.ZipInfo(arcname)
            zinfo.flag_bits |= 0x800  # UTF-8 flag
            with open(full_path, 'rb') as f:
                zip_out.writestr(zinfo, f.read())

print(f"Deployment ZIP successfully created at:\n{OUTPUT_ZIP}")
