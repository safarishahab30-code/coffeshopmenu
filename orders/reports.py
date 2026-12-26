from datetime import date, datetime, time, timedelta
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.db.models import BigIntegerField, Count, F, Q, Sum
from django.db.models.functions import TruncDate, TruncMonth
from django.utils import timezone

from .models import OrderItem, Order


def _sales_items():
    """استخراج آیتم‌های سفارش‌های معتبر (سفارش‌های کنسل نشده و پرداخت‌شده یا تحویل‌شده)"""
    return OrderItem.objects.filter(
        Q(order__paid=True) | Q(order__status__in=['completed', 'served'])
    ).exclude(order__status="cancelled")


def get_report_data(period="daily", start_date=None, end_date=None, year=None, start_hour=None, end_hour=None):
    tz = timezone.get_current_timezone()
    items = _sales_items()

    if start_hour is not None:
        items = items.filter(order__created_at__hour__gte=int(start_hour))
    if end_hour is not None:
        items = items.filter(order__created_at__hour__lte=int(end_hour))

    hour_filter_desc = ""
    if start_hour is not None and end_hour is not None:
        hour_filter_desc = f" (از ساعت {start_hour}:00 تا {end_hour}:59)"
    elif start_hour is not None:
        hour_filter_desc = f" (از ساعت {start_hour}:00 به بعد)"
    elif end_hour is not None:
        hour_filter_desc = f" (تا ساعت {end_hour}:59)"

    now_local = timezone.localtime(timezone.now())

    if period == "monthly":
        raw_year = year or now_local.year
        if raw_year > 1300 and raw_year < 1700:
            target_year = raw_year + 621
        else:
            target_year = raw_year

        start = datetime(target_year, 1, 1, tzinfo=tz)
        end = datetime(target_year + 1, 1, 1, tzinfo=tz)
        filtered_items = items.filter(order__created_at__gte=start, order__created_at__lt=end)

        if not filtered_items.exists() and items.exists():
            filtered_items = items

        rows = (
            filtered_items.annotate(period=TruncMonth("order__created_at", tzinfo=tz))
            .values("period")
            .annotate(
                order_count=Count("order_id", distinct=True),
                item_count=Sum("quantity"),
                revenue=Sum(F("price") * F("quantity"), output_field=BigIntegerField()),
            )
            .order_by("period")
        )
        period_label = "ماهانه"
        filter_label = f"سال {raw_year}{hour_filter_desc}"
    else:
        today = now_local.date()
        end_date = end_date or today
        start_date = start_date or end_date.replace(day=1)
        if start_date > end_date:
            start_date, end_date = end_date, start_date

        start = datetime.combine(start_date, time.min, tzinfo=tz)
        end = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=tz)
        filtered_items = items.filter(order__created_at__gte=start, order__created_at__lt=end)

        if not filtered_items.exists() and items.exists():
            filtered_items = items

        rows = (
            filtered_items.annotate(period=TruncDate("order__created_at", tzinfo=tz))
            .values("period")
            .annotate(
                order_count=Count("order_id", distinct=True),
                item_count=Sum("quantity"),
                revenue=Sum(F("price") * F("quantity"), output_field=BigIntegerField()),
            )
            .order_by("period")
        )
        period_label = "روزانه"
        filter_label = f"از {start_date.strftime('%Y/%m/%d')} تا {end_date.strftime('%Y/%m/%d')}{hour_filter_desc}"

    rows = list(rows)
    for row in rows:
        row["revenue"] = row["revenue"] or 0
        row["item_count"] = row["item_count"] or 0
        row["order_count"] = row["order_count"] or 0
        p_val = row.get("period")
        if p_val:
            row["label"] = p_val.strftime("%Y/%m/%d") if period == "daily" else p_val.strftime("%Y/%m")
        else:
            row["label"] = "-"
        row["revenue_display"] = f"{row['revenue']:,}"

    total_revenue = sum(row["revenue"] for row in rows)
    total_orders = sum(row["order_count"] for row in rows)
    total_items = sum(row["item_count"] for row in rows)
    average_order = total_revenue // total_orders if total_orders else 0

    top_items = list(
        filtered_items.values("menu_item__name")
        .annotate(
            sold_quantity=Sum("quantity"),
            revenue=Sum(F("price") * F("quantity"), output_field=BigIntegerField()),
        )
        .order_by("-revenue", "-sold_quantity")[:10]
    )
    for item in top_items:
        qty = item.get("sold_quantity") or 0
        rev = item.get("revenue") or 0
        item_name = item.get("menu_item__name", "")
        item["name"] = item_name
        item["quantity"] = qty
        item["sold_quantity"] = qty
        item["revenue"] = rev
        item["total"] = rev  # افزودن کلید total برای سازگاری کامل با قالب sales_report.html
        item["total_qty"] = qty
        item["total_amount"] = rev
        item["revenue_display"] = f"{rev:,}"

    return {
        "period": period,
        "period_label": period_label,
        "filter_label": filter_label,
        "start_date": start_date if period == "daily" else None,
        "end_date": end_date if period == "daily" else None,
        "year": raw_year if period == "monthly" else now_local.year,
        "start_hour": start_hour,
        "end_hour": end_hour,
        "rows": rows,
        "top_items": top_items,
        "total_revenue": total_revenue,
        "total_revenue_display": f"{total_revenue:,}",
        "total_sales": total_revenue,
        "total_orders": total_orders,
        "total_items": total_items,
        "average_order": average_order,
        "average_order_display": f"{average_order:,}",
    }


def export_xlsx(data):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "گزارش فروش"
    sheet.sheet_view.rightToLeft = True

    title_font = Font(name="Tahoma", size=15, bold=True, color="1F2937")
    header_font = Font(name="Tahoma", size=10, bold=True, color="FFFFFF")
    body_font = Font(name="Tahoma", size=10, color="1F2937")
    header_fill = PatternFill("solid", fgColor="176452")
    summary_fill = PatternFill("solid", fgColor="E8F5F1")
    thin = Side(style="thin", color="D1D5DB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal="center", vertical="center")
    right = Alignment(horizontal="right", vertical="center")

    sheet.merge_cells("A1:D1")
    sheet["A1"] = f"گزارش فروش {data['period_label']}"
    sheet["A1"].font = title_font
    sheet["A1"].alignment = center
    sheet.merge_cells("A2:D2")
    sheet["A2"] = data["filter_label"]
    sheet["A2"].font = body_font
    sheet["A2"].alignment = center

    summary_rows = [
        ("فروش کل (تومان)", data["total_revenue"], "تعداد سفارش", data["total_orders"]),
        ("تعداد آیتم فروخته‌شده", data["total_items"], "میانگین هر سفارش (تومان)", data["average_order"]),
    ]
    for row_index, values in enumerate(summary_rows, start=4):
        for column_index, value in enumerate(values, start=1):
            cell = sheet.cell(row=row_index, column=column_index, value=value)
            cell.font = body_font
            cell.fill = summary_fill
            cell.border = border
            cell.alignment = right if column_index % 2 else center
            if column_index in (2, 4):
                cell.number_format = "#,##0"

    headers = ["تاریخ", "تعداد سفارش", "تعداد آیتم", "فروش (تومان)"]
    header_row = 7
    for column_index, value in enumerate(headers, start=1):
        cell = sheet.cell(row=header_row, column=column_index, value=value)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = border
        cell.alignment = center

    for row_index, row in enumerate(data["rows"], start=header_row + 1):
        values = [row["label"], row["order_count"], row["item_count"], row["revenue"]]
        for column_index, value in enumerate(values, start=1):
            cell = sheet.cell(row=row_index, column=column_index, value=value)
            cell.font = body_font
            cell.border = border
            cell.alignment = center
            if column_index == 4:
                cell.number_format = "#,##0"

    for column_index, width in enumerate((18, 18, 18, 24), start=1):
        sheet.column_dimensions[get_column_letter(column_index)].width = width
    sheet.freeze_panes = f"A{header_row + 1}"

    top_sheet = workbook.create_sheet("پرفروش‌ترین‌ها")
    top_sheet.sheet_view.rightToLeft = True
    top_headers = ["نام آیتم", "تعداد فروش", "فروش (تومان)"]
    for column_index, value in enumerate(top_headers, start=1):
        cell = top_sheet.cell(row=1, column=column_index, value=value)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = border
        cell.alignment = center
    for row_index, item in enumerate(data["top_items"], start=2):
        values = [item.get("menu_item__name", item.get("name", "")), item["quantity"], item["revenue"]]
        for column_index, value in enumerate(values, start=1):
            cell = top_sheet.cell(row=row_index, column=column_index, value=value)
            cell.font = body_font
            cell.border = border
            cell.alignment = right if column_index == 1 else center
            if column_index == 3:
                cell.number_format = "#,##0"
    for column_index, width in enumerate((28, 16, 22), start=1):
        top_sheet.column_dimensions[get_column_letter(column_index)].width = width

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


_PDF_FONT_NAME = None


def _pdf_font_name():
    global _PDF_FONT_NAME
    if _PDF_FONT_NAME:
        return _PDF_FONT_NAME

    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    candidates = [
        settings.BASE_DIR / "static" / "fonts" / "Vazirmatn-Regular.ttf",
        Path("C:/Windows/Fonts/tahoma.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    ]
    for font_path in candidates:
        if font_path.exists():
            try:
                pdfmetrics.registerFont(TTFont("CafePersian", str(font_path)))
                _PDF_FONT_NAME = "CafePersian"
                return _PDF_FONT_NAME
            except Exception:
                pass

    _PDF_FONT_NAME = "Helvetica"
    return _PDF_FONT_NAME


def _rtl(text):
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(str(text)))
    except Exception:
        return str(text)


def export_pdf(data):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    font_name = _pdf_font_name()
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CafeReportTitle",
        parent=styles["Title"],
        fontName=font_name,
        fontSize=18,
        leading=24,
        alignment=1,
        textColor=colors.HexColor("#1F2937"),
    )
    meta_style = ParagraphStyle(
        "CafeReportMeta",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=10,
        leading=15,
        alignment=2,
        textColor=colors.HexColor("#4B5563"),
    )
    cell_style = ParagraphStyle(
        "CafeReportCell",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=9,
        leading=13,
        alignment=2,
        textColor=colors.HexColor("#1F2937"),
    )
    cell_center = ParagraphStyle(
        "CafeReportCellCenter",
        parent=cell_style,
        alignment=1,
    )

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
    )
    story = [
        Paragraph(_rtl(f"گزارش فروش {data['period_label']}"), title_style),
        Paragraph(_rtl(f"بازه گزارش: {data['filter_label']}"), meta_style),
        Spacer(1, 5 * mm),
    ]

    summary_data = [
        [
            Paragraph(_rtl("فروش کل (تومان)"), cell_style),
            Paragraph(f"{data['total_revenue']:,}", cell_center),
            Paragraph(_rtl("تعداد سفارش"), cell_style),
            Paragraph(str(data["total_orders"]), cell_center),
        ],
        [
            Paragraph(_rtl("تعداد آیتم فروخته‌شده"), cell_style),
            Paragraph(str(data["total_items"]), cell_center),
            Paragraph(_rtl("میانگین هر سفارش (تومان)"), cell_style),
            Paragraph(f"{data['average_order']:,}", cell_center),
        ],
    ]
    summary_table = Table(summary_data, colWidths=[55 * mm, 30 * mm, 55 * mm, 30 * mm])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#E8F5F1")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.extend([summary_table, Spacer(1, 7 * mm)])

    if data["rows"]:
        table_data = [
            [
                Paragraph(_rtl("فروش (تومان)"), cell_center),
                Paragraph(_rtl("تعداد آیتم"), cell_center),
                Paragraph(_rtl("تعداد سفارش"), cell_center),
                Paragraph(_rtl("تاریخ"), cell_center),
            ]
        ]
        for row in data["rows"]:
            table_data.append(
                [
                    Paragraph(f"{row['revenue']:,}", cell_center),
                    Paragraph(str(row["item_count"]), cell_center),
                    Paragraph(str(row["order_count"]), cell_center),
                    Paragraph(row["label"], cell_center),
                ]
            )
        table = Table(table_data, colWidths=[55 * mm, 45 * mm, 45 * mm, 45 * mm], repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#176452")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(table)
    else:
        story.append(Paragraph(_rtl("در این بازه فروشی ثبت نشده است."), meta_style))

    if data["top_items"]:
        story.extend([Spacer(1, 8 * mm), Paragraph(_rtl("پرفروش‌ترین آیتم‌ها"), meta_style), Spacer(1, 3 * mm)])
        top_data = [
            [
                Paragraph(_rtl("فروش (تومان)"), cell_center),
                Paragraph(_rtl("تعداد فروش"), cell_center),
                Paragraph(_rtl("نام آیتم"), cell_center),
            ]
        ]
        for item in data["top_items"]:
            item_name = item.get("menu_item__name") or item.get("name") or ""
            top_data.append(
                [
                    Paragraph(f"{item['revenue']:,}", cell_center),
                    Paragraph(str(item["quantity"]), cell_center),
                    Paragraph(_rtl(item_name), cell_center),
                ]
            )
        top_table = Table(top_data, colWidths=[55 * mm, 45 * mm, 90 * mm], repeatRows=1)
        top_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#176452")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(top_table)

    document.build(story)
    return buffer.getvalue()
