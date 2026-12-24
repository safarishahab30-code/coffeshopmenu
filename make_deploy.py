import os
import zipfile

# مسیر پوشه‌ای که فایل make_deploy.py داخل آن قرار دارد
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# نام و مسیر فایل ZIP خروجی
ZIP_FILENAME = "cafesoore_deploy.zip"
OUTPUT_ZIP = os.path.join(PROJECT_DIR, ZIP_FILENAME)

# پوشه‌هایی که نباید وارد بستهٔ دیپلوی شوند
EXCLUDE_DIRS = {
    ".git",
    ".vscode",
    ".idea",
    "__pycache__",
    "venv",
    ".venv",
    "env",
    ".pytest_cache",
    "data",
    "backups",
}

# پسوند فایل‌هایی که نباید وارد ZIP شوند
EXCLUDE_EXTS = {
    ".pyc",
    ".pyo",
    ".pyd",
    ".sqlite3",
    ".sqlite3-journal",
    ".sqlite3-wal",
    ".sqlite3-shm",
}

print(f"Starting clean deployment package inside: {PROJECT_DIR}")

with zipfile.ZipFile(OUTPUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zip_out:
    for root, dirs, files in os.walk(PROJECT_DIR):
        # جلوگیری از پیمایش پوشه‌های غیرضروری
        dirs[:] = [
            directory
            for directory in dirs
            if directory not in EXCLUDE_DIRS
        ]

        for filename in files:
            # فایل‌های ZIP را وارد بسته نکن
            if filename.lower().endswith(".zip"):
                continue

            # فایل‌های سیستمی موقت و فایل محیطی را وارد بسته نکن
            if filename in {".DS_Store", "Thumbs.db", ".env"}:
                continue

            # حذف فایل‌های دیتابیس و فایل‌های کامپایل‌شده
            extension = os.path.splitext(filename)[1].lower()
            if extension in EXCLUDE_EXTS:
                continue

            full_path = os.path.join(root, filename)
            archive_path = os.path.relpath(
                full_path,
                PROJECT_DIR,
            ).replace("\\", "/")

            with open(full_path, "rb") as source_file:
                zip_out.writestr(
                    archive_path,
                    source_file.read(),
                )

print("\nDeployment ZIP successfully created at:")
print(OUTPUT_ZIP)
