"""Final PDF + Excel of the Hamkadeh 21 Aban special-day reward, to the 4 Hamkadeh channels.

The reward was over before it was built (user 1405/08/24): one final slot,
two files per channel with the same caption.
"""

import base64
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from core.reward_helpers import render_html_to_pdf
from Senders.message import OutboundMessage

from .builder import COMMISSION_PCT

RECIPIENTS = [
    "کانال گزارشات روتین",
    "2کانال گزارشات سرپرستان همکده",
    "2 کانال گزارشات سوپروایزران همکده",
    "کارشناسان فروش همکده",
]
FESTIVAL = "جشنواره پاداش‌های میلیونی همکده"
TITLE = "پاداش ویژه روز ۲۱ آبان"
_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs")
_LOGO_PATH = os.path.join(_HERE, "assets", "logo_icon.png")
_FONTS = r"C:\Windows\Fonts"
_FILE_BASENAME = "گزارش نهایی پاداش ویژه روز 21 آبان همکده"
_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}
WINDOW_TEXT = "پنج‌شنبه ۲۱ آبان، کل روز (ساعت ۰۰:۰۰ تا ۲۴:۰۰)"
RULE = "🎯 ملاک دریافت پاداش: ثبت و وصول کارتابلی فاکتور در روز ۲۱ آبان"


def _fa(value):
    return str(value).translate(_FA)


def _num(value):
    return _fa(f"{int(round(value)):,}")


def _b64(path):
    with open(path, "rb") as stream:
        return base64.b64encode(stream.read()).decode("ascii")


# ---- pdf --------------------------------------------------------------------

def _report_html(report):
    cards = [
        ("کارشناسان مشمول پاداش", _num(report["experts_count"]), "نفر"),
        ("فاکتورهای مشمول", _num(report["invoices_count"]), "فاکتور"),
        ("مجموع پاداش", _num(report["total_prize_toman"]), "تومان 🎁"),
        ("مجموع درآمد (پورسانت + پاداش)", _num(report["total_income_toman"]), "تومان"),
    ]
    card_html = "".join(f'<div class="card"><div>{k}</div><b>{v}</b><small>{u}</small></div>' for k, v, u in cards)

    pack_rows = "".join(
        f'<tr><td class="name">{p["package"]}</td><td>{_num(p["price"])}</td><td>{_num(p["commission"])}</td>'
        f'<td class="prize">{_num(p["prize"])}</td><td>{_num(p["income"])}</td><td>{_fa(int(p["count"]))}</td></tr>'
        for _, p in report["packages"].iterrows())

    rows = []
    for _, row in report["table"].iterrows():
        pos = int(row["position"])
        bg = "#f1eefb" if pos % 2 else "#faf8ff"
        rows.append(
            f'<tr style="background:{bg}"><td>{_MEDALS.get(pos, "")} {_fa(pos)}</td>'
            f'<td class="name">{row["کارشناس"]}</td><td>{row["supervisor"]}</td><td>{row["sarparast"]}</td>'
            f'<td>{_fa(int(row["invoices"]))}</td><td>{_num(row["amount_toman"])}</td>'
            f'<td>{_num(row["commission_toman"])}</td><td class="prize">{_num(row["prize_toman"])}</td>'
            f'<td>{_num(row["income_toman"])}</td></tr>')
    body = "".join(rows) or '<tr><td colspan="9" class="empty">فاکتور مشمولی ثبت و وصول نشده است.</td></tr>'

    css = f"""@font-face {{font-family:Y;src:url(data:font/ttf;base64,{_b64(os.path.join(_FONTS, 'W_yekan.ttf'))}) format('truetype');font-weight:normal}}
    @font-face {{font-family:Y;src:url(data:font/ttf;base64,{_b64(os.path.join(_FONTS, 'W_yekan Bold.ttf'))}) format('truetype');font-weight:bold}}
    @font-face {{font-family:Y;src:local('Tahoma');font-weight:normal;unicode-range:U+0030-0039,U+06F0-06F9,U+0660-0669,U+066A-066C,U+0025,U+002B-002E,U+003A,U+2212}}
    @font-face {{font-family:Y;src:local('Tahoma Bold');font-weight:bold;unicode-range:U+0030-0039,U+06F0-06F9,U+0660-0669,U+066A-066C,U+0025,U+002B-002E,U+003A,U+2212}}
    body {{margin:0;font-family:Y,Tahoma,sans-serif;color:#232323}} .wrap {{width:1150px;padding-bottom:26px}}
    .band {{background:linear-gradient(135deg,#6a4bc4,#3b2479);padding:30px;text-align:center;color:white}}
    .fest {{font-size:20px;color:#e4dcff}} .title {{font-size:31px;font-weight:bold}} .sub {{font-size:19px;margin-top:12px;color:#e4dcff}}
    .pills {{display:flex;justify-content:center;gap:12px;margin-top:18px}} .pill {{background:#ffffff25;border:1px solid #ffffff70;border-radius:24px;padding:10px 20px}}
    .cards {{display:flex;gap:14px;margin:22px 30px 0}} .card {{flex:1;text-align:center;background:#f5f2ff;border:1px solid #d9cff7;border-radius:14px;padding:14px 8px;color:#3b2479}}
    .card b {{display:block;font-size:24px;margin:6px}} .card small {{color:#6a4bc4}}
    .rule {{margin:16px 30px 0;padding:12px 16px;background:#fff8e6;border:1px solid #f3dc9b;border-radius:12px;color:#7a5a00;text-align:center}}
    h3 {{margin:22px 30px 0;color:#3b2479}}
    table {{width:calc(100% - 60px);margin:12px 30px 0;border-collapse:collapse}} th {{background:#3b2479;color:white;padding:11px 5px}}
    table.packs th {{background:#6a4bc4}} table.packs tr:nth-child(odd) {{background:#faf8ff}}
    td {{text-align:center;padding:8px 5px;border-bottom:1px solid #e6e0f5}} td.name {{text-align:right;font-weight:bold}} td.prize {{font-weight:bold;color:#3b2479}}
    .empty {{padding:24px;color:#8a7a66}} .foot {{margin:22px 30px 0;padding-top:12px;border-top:2px solid #6a4bc4;text-align:center;color:#3b2479}}
    """
    return f"""<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><style>{css}</style><body><div class="wrap"><header class="band">
    <div style="display:flex;align-items:center;justify-content:center;gap:16px"><div style="background:#fff;border-radius:14px;padding:7px 14px"><img style="height:46px;display:block" src="data:image/png;base64,{_b64(_LOGO_PATH)}"></div>
    <div><div class="fest">🎉 {FESTIVAL}</div><div class="title">{TITLE}</div></div></div>
    <div class="pills"><div class="pill">📅 بازه: <b>{WINDOW_TEXT}</b></div><div class="pill">📌 <b>نتیجه نهایی</b></div></div></header>
    <section class="cards">{card_html}</section><div class="rule">{RULE}</div>
    <h3>جدول پاداش بسته‌ها</h3>
    <table class="packs"><thead><tr><th>نام بسته</th><th>قیمت بسته (تومان)</th><th>پورسانت {_fa(COMMISSION_PCT)}٪ (تومان)</th>
    <th>پاداش (تومان)</th><th>جمع درآمد (تومان)</th><th>تعداد فروش</th></tr></thead><tbody>{pack_rows}</tbody></table>
    <h3>کارشناسان مشمول پاداش</h3>
    <table><thead><tr><th>ردیف</th><th>کارشناس</th><th>سوپروایزر</th><th>سرپرست</th><th>تعداد فاکتور</th>
    <th>مبلغ فاکتورها (تومان)</th><th>پورسانت (تومان)</th><th>پاداش (تومان)</th><th>جمع درآمد (تومان)</th></tr></thead><tbody>{body}</tbody></table>
    <div class="foot">واحد سازنده گزارش: <b>واحد آنالیز گزارشات</b></div></div></body></html>"""


# ---- xlsx -------------------------------------------------------------------

_DARK, _LIGHT, _SOFT = "3B2479", "6A4BC4", "F1EEFB"
_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _sheet(ws, heading, headers, rows, totals, money_cols):
    ws.sheet_view.rightToLeft = True
    n = len(headers)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n)
    c = ws.cell(row=1, column=1, value=heading)
    c.font = Font(name="Tahoma", size=13, bold=True, color="FFFFFF")
    c.fill = PatternFill(fill_type="solid", fgColor=_DARK)
    c.alignment = _CENTER
    ws.row_dimensions[1].height = 30
    for col, name in enumerate(headers, start=1):
        c = ws.cell(row=2, column=col, value=name)
        c.font = Font(name="Tahoma", size=11, bold=True, color="FFFFFF")
        c.fill = PatternFill(fill_type="solid", fgColor=_LIGHT)
        c.alignment = _CENTER
    ws.row_dimensions[2].height = 30
    all_rows = [*rows, totals] if totals else rows
    for i, values in enumerate(all_rows, start=3):
        is_total = bool(totals) and i == 3 + len(rows)
        for col, value in enumerate(values, start=1):
            c = ws.cell(row=i, column=col, value=value)
            c.font = Font(name="Tahoma", size=11, bold=is_total)
            c.alignment = _CENTER
            if is_total:
                c.fill = PatternFill(fill_type="solid", fgColor=_SOFT)
            if col in money_cols:
                c.number_format = "#,##0"
    for col in range(1, n + 1):
        longest = max([len(str(headers[col - 1]))] + [len(str(r[col - 1])) for r in all_rows])
        ws.column_dimensions[get_column_letter(col)].width = max(12, min(longest + 4, 36))
    ws.freeze_panes = ws.cell(row=3, column=1)


def expert_rows(report):
    rows = [[int(r["position"]), r["کارشناس"], r["supervisor"], r["sarparast"], int(r["invoices"]),
             int(r["amount_toman"]), int(r["commission_toman"]), int(r["prize_toman"]), int(r["income_toman"])]
            for _, r in report["table"].iterrows()]
    headers = ["ردیف", "کارشناس", "سوپروایزر", "سرپرست", "تعداد فاکتور مشمول", "مبلغ فاکتورها (تومان)",
               "پورسانت (تومان)", "پاداش (تومان)", "جمع درآمد - پورسانت + پاداش (تومان)"]
    totals = ["جمع", "", "", ""] + [sum(r[i] for r in rows) for i in range(4, 9)]
    return headers, rows, totals


def build_xlsx(report, path, heading):
    wb = Workbook()
    headers, rows, totals = expert_rows(report)
    _sheet(wb.active, heading, headers, rows, totals, {6, 7, 8, 9})
    wb.active.title = "کارشناسان"

    ws = wb.create_sheet("فاکتورها")
    rows = [[i + 1, r["serial"], r["کارشناس"], r["supervisor"], r["package"], int(r["amount_toman"]),
             r["entry"], r["payment"], r["registered_at"], r["collected_at"], r["last_consultant"],
             int(r["commission_toman"]), int(r["prize_toman"]), int(r["income_toman"])]
            for i, (_, r) in enumerate(report["invoices"].iterrows())]
    headers = ["ردیف", "سریال فاکتور", "کارشناس", "سوپروایزر", "بسته", "مبلغ فاکتور (تومان)", "نوع ثبت",
               "نوع پرداخت", "تاریخ ثبت", "تاریخ وصول", "آخرین مشاوره", "پورسانت (تومان)", "پاداش (تومان)",
               "جمع درآمد (تومان)"]
    totals = ["جمع", "", "", "", "", sum(r[5] for r in rows), "", "", "", "", "",
              sum(r[11] for r in rows), sum(r[12] for r in rows), sum(r[13] for r in rows)]
    _sheet(ws, f"{heading} - فاکتورهای مشمول", headers, rows, totals, {6, 12, 13, 14})

    ws = wb.create_sheet("جدول بسته‌ها")
    rows = [[p["package"], int(p["price"]), int(p["commission"]), int(p["prize"]), int(p["income"]),
             int(p["count"]), int(p["prize_total"])] for _, p in report["packages"].iterrows()]
    headers = ["نام بسته", "قیمت بسته (تومان)", f"پورسانت {COMMISSION_PCT}% (تومان)", "پاداش (تومان)",
               "جمع درآمد (تومان)", "تعداد فروش", "مجموع پاداش (تومان)"]
    totals = ["جمع", "", "", "", "", sum(r[5] for r in rows), sum(r[6] for r in rows)]
    _sheet(ws, f"{heading} - جدول پاداش بسته‌ها", headers, rows, totals, {2, 3, 4, 5, 7})
    wb.save(path)
    return path


# ---- render -----------------------------------------------------------------

def caption(report):
    return (f"📌 نتیجه نهایی {TITLE} همکده\n🎉 {FESTIVAL}\n"
            f"📅 {WINDOW_TEXT} - ملاک: ثبت و وصول کارتابلی در روز ۲۱ آبان\n"
            f"👥 کارشناسان مشمول: {_fa(report['experts_count'])} نفر | "
            f"🧾 فاکتورهای مشمول: {_fa(report['invoices_count'])} | "
            f"💰 مجموع پاداش: {_num(report['total_prize_toman'])} تومان")


def render(report, reward_id, slot):
    stamp = report["slot_jdt"].strftime("%Y_%m_%d_%H%M")
    out_dir = os.path.join(_OUTPUT_DIR, stamp)
    os.makedirs(out_dir, exist_ok=True)
    pdf_path = os.path.join(out_dir, f"{_FILE_BASENAME}.pdf")
    # scale 2: 118 rows at the default scale 3 exceed Chromium's 16384px screenshot limit
    render_html_to_pdf(_report_html(report), os.path.join(out_dir, f"{_FILE_BASENAME}.png"), pdf_path, scale=2)
    xlsx_path = build_xlsx(report, os.path.join(out_dir, f"{_FILE_BASENAME}.xlsx"), f"{TITLE} همکده - {FESTIVAL}")
    text = caption(report)
    return [
        OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=name, chat_user_id="",
                        contact=name, text=text, image=path,
                        report_destination=True)
        for name in RECIPIENTS
        for path in (pdf_path, xlsx_path)
    ]
