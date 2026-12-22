import qrcode
from PIL import Image, ImageDraw, ImageFont

# آدرس پایه سایت زنده تو روی لیارا
BASE_URL = "https://cafesoore.liara.run"

tables = [
    {"num": 1, "name": "میز شماره ۱", "url": f"{BASE_URL}/?table=1"},
    {"num": 2, "name": "میز شماره ۲", "url": f"{BASE_URL}/?table=2"},
    {"num": 3, "name": "میز شماره ۳", "url": f"{BASE_URL}/?table=3"},
]

for t in tables:
    # 1. ساخت کیو‌آر کد با تصحیح خطای بالا (High Error Correction)
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=12,
        border=2,
    )
    qr.add_data(t["url"])
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#1a1a1a", back_color="#ffffff").convert("RGB")

    # 2. ابعاد کادر کارت رومیزی (سایز متناسب با پرینت ۱۰×۱۵ یا کارت استاندارد)
    card_w, card_h = 700, 950
    card = Image.new("RGB", (card_w, card_h), "#fcfbf7")
    draw = ImageDraw.Draw(card)

    # حاشیه طلایی/قهوه‌ای شیک
    draw.rectangle([25, 25, card_w - 25, card_h - 25], outline="#c5a059", width=4)
    draw.rectangle([35, 35, card_w - 35, card_h - 35], outline="#e5d5b5", width=1)

    # چسباندن QR کد دقیقاً در مرکز
    qr_w, qr_h = qr_img.size
    offset_x = (card_w - qr_w) // 2
    offset_y = 280
    card.paste(qr_img, (offset_x, offset_y))

    filename = f"table_{t['num']}_qr.png"
    card.save(filename, quality=95)
    print(f"✅ کارت {t['name']} با موفقیت ساخته شد: {filename} -> {t['url']}")
