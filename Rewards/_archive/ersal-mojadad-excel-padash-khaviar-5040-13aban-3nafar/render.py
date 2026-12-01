"""
ersal-mojadad-excel-padash-khaviar-5040-13aban-3nafar/render.py

One xlsx per recipient (user 2026-11-07: final reports for these three people
are always Excel and must state the reward's name, subject and window).
"""

import os

import jdatetime
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from Senders.message import OutboundMessage

RECIPIENTS = [
    ("پگاه خزائی", "p.khazaii"),
    ("لیلا اکبرلو", "l.akbarloo"),
    ("میترا سرخوش", "msarkhosh"),
]

REWARD_NAME = "پاداش کرم دور چشم خاویار 5040 - ثبت و وصول ۱۳ آبان"
REWARD_SUBJECT = "ثبت و وصول کارتابلی کرم دور چشم خاویار توسط کارشناسان فروش 5040"
REWARD_WINDOW = "از ۱۳ آبان ۱۴۰۵ ساعت ۰۰:۰۰:۰۰ تا ۱۳ آبان ۱۴۰۵ ساعت ۲۳:۵۹:۵۹"
REWARD_RULE = ("ثبت و وصول فاکتور هر دو داخل همین بازه؛ بسته تکی ۱۰۰٬۰۰۰ تومان و "
               "پک دوتایی ۱۵۰٬۰۰۰ تومان پاداش")

_FILE_BASENAME = f"گزارش نهایی {REWARD_NAME} ۱۴۰۵"
_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs")

_DARK, _LIGHT, _SOFT = "2457A7", "4A7BC8", "EFF5FC"
_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
_RIGHT = Alignment(horizontal="right", vertical="center", wrap_text=True)
_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

_HEADERS = ["رتبه", "کارشناس", "سوپروایزر", "بسته تکی", "پک دوتایی", "تعداد فاکتور", "پاداش (تومان)"]
_WIDTHS = [8, 34, 30, 12, 12, 14, 18]


def _write_xlsx(path, report, updated):
    table = report["table"]
    wb = Workbook()
    ws = wb.active
    ws.title = "گزارش نهایی"
    ws.sheet_view.rightToLeft = True
    n = len(_HEADERS)
    for col, width in enumerate(_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(col)].width = width

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n)
    title = ws.cell(row=1, column=1, value=f"گزارش نهایی {REWARD_NAME}")
    title.font = Font(name="Tahoma", size=14, bold=True, color="FFFFFF")
    title.fill = PatternFill(fill_type="solid", fgColor=_DARK)
    title.alignment = _CENTER
    ws.row_dimensions[1].height = 30

    info = [
        ("موضوع پاداش", REWARD_SUBJECT),
        ("بازه پاداش", REWARD_WINDOW),
        ("شرایط و مبلغ", REWARD_RULE),
        ("کارشناسان مشمول", len(table)),
        ("مجموع پاداش (تومان)", int(table["prize_toman"].sum())),
        ("وضعیت داده", updated),
    ]
    for row, (label, value) in enumerate(info, start=2):
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=n)
        c = ws.cell(row=row, column=1, value=label)
        c.font = Font(name="Tahoma", size=11, bold=True, color=_DARK)
        c.fill = PatternFill(fill_type="solid", fgColor=_SOFT)
        c.alignment = _RIGHT
        c = ws.cell(row=row, column=3, value=value)
        c.font = Font(name="Tahoma", size=11)
        c.alignment = _RIGHT
        if isinstance(value, int):
            c.number_format = "#,##0"
        ws.row_dimensions[row].height = 22

    header_row = len(info) + 3
    for col, name in enumerate(_HEADERS, start=1):
        c = ws.cell(row=header_row, column=col, value=name)
        c.font = Font(name="Tahoma", size=11, bold=True, color="FFFFFF")
        c.fill = PatternFill(fill_type="solid", fgColor=_LIGHT)
        c.alignment = _CENTER

    row = header_row
    for rank, (_, r) in enumerate(table.iterrows(), start=1):
        row = header_row + rank
        values = [rank, r["کارشناس"], r["سوپروایزر"], int(r["single_packs"]), int(r["double_packs"]),
                  int(r["invoices"]), int(r["prize_toman"])]
        for col, value in enumerate(values, start=1):
            c = ws.cell(row=row, column=col, value=value)
            c.font = Font(name="Tahoma", size=11)
            c.alignment = _CENTER
        ws.cell(row=row, column=7).number_format = "#,##0"

    total_row = row + 1
    totals = ["جمع", "", "", int(table["single_packs"].sum()), int(table["double_packs"].sum()),
              int(table["invoices"].sum()), int(table["prize_toman"].sum())]
    for col, value in enumerate(totals, start=1):
        c = ws.cell(row=total_row, column=col, value=value)
        c.font = Font(name="Tahoma", size=11, bold=True)
        c.fill = PatternFill(fill_type="solid", fgColor=_SOFT)
        c.alignment = _CENTER
    ws.cell(row=total_row, column=7).number_format = "#,##0"

    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
    wb.save(path)


def render(report, reward_id, slot):
    out_dir = os.path.join(_OUTPUT_DIR, report["slot_jdt"].strftime("%Y_%m_%d_%H%M"))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{_FILE_BASENAME}.xlsx")
    now = jdatetime.datetime.now().strftime("%Y/%m/%d ساعت %H:%M").translate(_FA)
    updated = f"نتیجه نهایی - داده‌ها به‌روزرسانی‌شده در {now}"
    _write_xlsx(path, report, updated)

    caption = (f"گزارش نهایی {REWARD_NAME}\n"
               f"موضوع: {REWARD_SUBJECT}\n"
               f"بازه: {REWARD_WINDOW}\n"
               f"📌 {updated}")
    return [
        OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=contact,
                        chat_user_id=username, contact=contact, text=caption, image=path)
        for contact, username in RECIPIENTS
    ]
