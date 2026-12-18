import os
import django

# تنظیم محیط جنگو
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from orders.models import MenuCategory, MenuItem

def populate_cafe_menu():
    print("=" * 60)
    print("شروع افزودن منوی واقعی 'کافه انقلاب' به دیتابیس...")
    print("=" * 60)

    # استخراج دقیق منو از تصویر (قیمت‌ها به تومان فرض شده‌اند؛ مثلاً ۱۶۵ -> 165,000)
    menu_data = {
        "قهوه گرم": [
            {"name": "اسپرسو", "price": 165000},
            {"name": "دبل اسپرسو", "price": 195000},
            {"name": "آمریکانو", "price": 165000},
            {"name": "دبل آمریکانو", "price": 195000},
            {"name": "ترک", "price": 250000},
            {"name": "یونانی", "price": 280000},
            {"name": "فرانسه", "price": 360000},
            {"name": "کورتادو", "price": 230000},
            {"name": "کاپوچینو کلاسیک", "price": 270000},
            {"name": "کاپوچینو فندق شکلات", "price": 300000},
            {"name": "لته", "price": 280000},
            {"name": "ماکیاتولته", "price": 280000},
            {"name": "ماکیاتو کارامل", "price": 320000},
            {"name": "فندق لته", "price": 320000},
            {"name": "وانیلا لته", "price": 320000},
            {"name": "سینامون لته", "price": 320000},
            {"name": "هانی لته", "price": 320000},
            {"name": "موکاپچینو", "price": 320000},
            {"name": "شیر نسکافه", "price": 285000},
            {"name": "هات چاکلت کلاسیک", "price": 290000},
            {"name": "هات چاکلت نوتلا", "price": 350000},
            {"name": "هات چاکلت وانیل", "price": 330000},
            {"name": "وایت چاکلت", "price": 280000},
            {"name": "شیر عسل", "price": 210000},
            {"name": "شیر عسل دارچینی", "price": 230000}
        ],
        "قهوه سرد": [
            {"name": "کان هیلو", "price": 210000},
            {"name": "آیس آمریکانو", "price": 220000},
            {"name": "آیس لته", "price": 300000},
            {"name": "آیس کارامل ماکیاتو", "price": 340000},
            {"name": "آیس فندق ماکیاتو", "price": 340000},
            {"name": "آیس وانیلا ماکیاتو", "price": 340000},
            {"name": "آیس موکا", "price": 340000},
            {"name": "آفوگاتو", "price": 330000},
            {"name": "کوک اسپرسو", "price": 300000}
        ],
        "چای": [
            {"name": "چای ماسالا", "price": 280000},
            {"name": "چای کرک", "price": 270000},
            {"name": "چای سبز", "price": 220000},
            {"name": "چای سیاه", "price": 140000},
            {"name": "چای لیمو", "price": 160000},
            {"name": "چای لته", "price": 240000},
            {"name": "چای ترش", "price": 230000},
            {"name": "چای میوه‌های فصل", "price": 230000}
        ],
        "دمنوش": [
            {"name": "آرامش", "price": 260000, "description": "سیب، طارونه، چای کوهی، لیمو عمانی، سنتی‌بل، ترخون"},
            {"name": "نشاط‌آور", "price": 260000, "description": "زرشک، دارچین، هل، میخک، گل سرخ، پرچم گل گاوزبان"},
            {"name": "تناسب", "price": 260000, "description": "پودر چای سبز، لیمو عمانی، چای هندوستان"},
            {"name": "سلامت", "price": 250000, "description": "کیسه پونه، کاکوتی، پونه، گل سرخ، لیمو عمانی"},
            {"name": "معطر", "price": 260000, "description": "گل سرخ، بهار نارنج، هل، دارچین"},
            {"name": "گل گاوزبان", "price": 240000},
            {"name": "آویشن", "price": 240000},
            {"name": "زعفران", "price": 300000, "description": "زعفران، گل، هل، دارچین، بهار نارنج"},
            {"name": "انرژی", "price": 260000, "description": "نعنا، پونه، رزماری، کاکوتی"}
        ],
        "شیک": [
            {"name": "انبه", "price": 400000},
            {"name": "نوتلا", "price": 440000},
            {"name": "بادام زمینی", "price": 440000},
            {"name": "کیت کت", "price": 460000},
            {"name": "اسنیکرز", "price": 460000},
            {"name": "لوتوس", "price": 440000},
            {"name": "طالبی", "price": 380000},
            {"name": "توت فرنگی", "price": 440000},
            {"name": "نسکافه", "price": 410000},
            {"name": "موز وانیل", "price": 450000},
            {"name": "شکلات", "price": 410000},
            {"name": "وانیل", "price": 390000},
            {"name": "اسپرسو", "price": 460000},
            {"name": "موز و شکلات", "price": 460000},
            {"name": "موز نسکافه", "price": 460000}
        ],
        "اسموتی": [
            {"name": "اسموتی انبه", "price": 410000},
            {"name": "اسموتی آناناس", "price": 410000},
            {"name": "اسموتی توت‌فرنگی", "price": 400000},
            {"name": "اسموتی موز", "price": 410000}
        ],
        "فراپه": [
            {"name": "فراپه موز", "price": 410000},
            {"name": "فراپه هلو", "price": 420000},
            {"name": "فراپه کارامل", "price": 400000},
            {"name": "فراپه نسکافه", "price": 400000},
            {"name": "فراپه شکلات", "price": 420000}
        ],
        "کوکتل": [
            {"name": "کوکتل میوه‌ای", "price": 420000},
            {"name": "کوکتل هاوایی", "price": 440000},
            {"name": "لیموناد", "price": 340000},
            {"name": "موهیتو", "price": 370000},
            {"name": "نوشیدنی لیمو", "price": 290000},
            {"name": "نوشیدنی بیدمشک", "price": 290000},
            {"name": "نوشیدنی بهارنارنج", "price": 290000},
            {"name": "خیار و سکنجبین", "price": 290000}
        ],
        "گلاسه": [
            {"name": "گلاسه شکلات", "price": 540000},
            {"name": "کافه گلاسه", "price": 550000},
            {"name": "گلاسه توت فرنگی", "price": 540000},
            {"name": "گلاسه موز", "price": 550000}
        ],
        "غذا": [
            {"name": "لازانیا مرغ", "price": 730000},
            {"name": "لازانیا ژامبون", "price": 730000},
            {"name": "لازانیا گوشت", "price": 750000},
            {"name": "پاستا", "price": 700000},
            {"name": "سیب زمینی تنوری", "price": 530000}
        ],
        "کیک": [
            {"name": "شکلاتی", "price": 310000},
            {"name": "چیزکیک", "price": 300000},
            {"name": "کیک روز", "price": 0}
        ]
    }

    total_categories = 0
    total_items = 0

    for cat_name, items in menu_data.items():
        category, created = MenuCategory.objects.get_or_create(name=cat_name)
        if created:
            total_categories += 1
            print(f"\n📁 دسته‌بندی جدید: {cat_name}")
        else:
            print(f"\n📁 دسته‌بندی موجود: {cat_name}")

        for item_data in items:
            item, item_created = MenuItem.objects.get_or_create(
                category=category,
                name=item_data["name"],
                defaults={
                    "price": item_data["price"],
                    "description": item_data.get("description", ""),
                    "is_active": True
                }
            )
            if item_created:
                total_items += 1
                print(f"   ➕ اضافه شد: {item.name} ({item.price} تومان)")
            else:
                item.price = item_data["price"]
                item.description = item_data.get("description", "")
                item.is_active = True
                item.save()
                print(f"   🔄 به‌روزرسانی شد: {item.name} ({item.price} تومان)")

    print("\n" + "=" * 60)
    print(f"🎉 منوی کافه انقلاب با موفقیت بارگذاری شد!")
    print(f"📊 دسته‌بندی‌ها: {total_categories} | آیتم‌ها: {total_items}")
    print("=" * 60)

if __name__ == '__main__':
    populate_cafe_menu()
