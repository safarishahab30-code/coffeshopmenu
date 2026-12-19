
import os
import shutil
from datetime import datetime
from django.core.management.base import BaseCommand
from django.conf import settings
from django.core.management import call_command

class Command(BaseCommand):
    help = 'از دیتابیس کافه بک‌آپ خودکار و زمان‌دار تهیه می‌کند'

    def handle(self, *args, **kwargs):
        backup_dir = settings.BASE_DIR / 'backups'
        backup_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')

        # 1. بک‌آپ داده‌ها در قالب JSON
        json_backup_path = backup_dir / f"db_backup_{timestamp}.json"
        self.stdout.write("در حال تهیه خروجی داده‌ها...")
        with open(json_backup_path, 'w', encoding='utf-8') as f:
            call_command('dumpdata', '--natural-foreign', '--natural-primary', exclude=['contenttypes', 'auth.permission'], stdout=f)

        # 2. در صورت استفاده از SQLite، کپی مستقیم فایل دیتابیس
        db_path = settings.DATABASES['default']['NAME']
        if os.path.exists(db_path):
            sqlite_backup_path = backup_dir / f"sqlite_backup_{timestamp}.sqlite3"
            shutil.copy2(db_path, sqlite_backup_path)

        self.stdout.write(self.style.SUCCESS(f"✅ پشتیبان‌گیری با موفقیت در پوشه backups انجام شد:\n- {json_backup_path.name}\n- {sqlite_backup_path.name if os.path.exists(db_path) else ''}"))
