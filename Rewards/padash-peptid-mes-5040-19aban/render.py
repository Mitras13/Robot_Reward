"""PDF + Excel of today's copper-peptide tonic reward, to the 4 5040 channels.

Two files per channel, same per-slot caption (user 1405/08/19). The caption
carries the slot time: the sender's duplicate-batch fingerprint is
contact+caption only, so a fixed caption would make every slot after the first
look already sent (lesson from padash-gelodi-hozori-5040-18aban).
"""

import base64
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from core.reward_helpers import render_html_to_pdf
from Senders.message import OutboundMessage

from .builder import PRODUCT_NAME

RECIPIENTS = [
    "کانال گزارشات روتین",
    "2کانال گزارشات سرپرستان 5040",
    "2 کانال گزارشات سوپروایزران 5040",
    "کارشناسان فروش 5040",
]
TITLE = "پاداش ویژه فروش امروز ۱۹ آبان - تونیک ضدریزش پپتید مس"
_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs")
_LOGO_PATH = os.path.join(_HERE, "assets", "logo_icon.png")
_FONTS = r"C:\Windows\Fonts"
_FILE_BASENAME = "گزارش پاداش ویژه فروش امروز 5040 - تونیک پپتید مس (19 آبان)"
_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_MONTHS = ["", "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
_MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}
RULE = ("🎯 هر فاکتور دوعددی وصول‌شده ۱۰۰,۰۰۰ تومان و هر فاکتور سه‌عددی ۱۵۰,۰۰۰ تومان "
        "- ملاک: ثبت و وصول کارتابلی فاکتور در ۱۹ آبان")


def _fa(value):
    return str(value).translate(_FA)


def _num(value):
    return _fa(f"{int(round(value)):,}")


def _when(jdt, seconds=False):
    fmt = "%H:%M:%S" if seconds else "%H:%M"
    return f"{_fa(jdt.day)} {_MONTHS[jdt.month]} ساعت {_fa(jdt.strftime(fmt))}"


def _b64(path):
    with open(path, "rb") as stream:
        return base64.b64encode(stream.read()).decode("ascii")


# ---- pdf --------------------------------------------------------------------

def _report_html(report):
    table = report["table"]
    window = (f"بازه: <b>{_when(report['period_start'])} تا "
              f"{_when(report['campaign_end'], seconds=True)}</b>")
    cutoff = ("📌 <b>نتیجه نهایی</b>" if report["is_final"]
              else f"🕒 داده‌ها تا: <b>{_when(report['period_end'])}</b>")
    cards = [
        ("کارشناسان مشمول پاداش", _num(report["experts_count"]), "نفر"),
        ("فاکتورهای دوعددی", _num(report["two_count"]), "فاکتور"),
        ("فاکتورهای سه‌عددی", _num(report["three_count"]), "فاکتور"),
        ("مجموع پاداش", _num(report["total_prize_toman"]), "تومان 🎁"),
    ]
    card_html = "".join(f'<div class="card"><div>{k}</div><b>{v}</b><small>{u}</small></div>' for k, v, u in cards)
    rows = []
    for _, row in table.iterrows():
        pos = int(row["position"])
        bg = "#fff3ea" if pos % 2 else "#fffaf6"
        rows.append(
            f'<tr style="background:{bg}"><td>{_MEDALS.get(pos, "")} {_fa(pos)}</td>'
            f'<td class="name">{row["کارشناس"]}</td><td>{row["supervisor"]}</td><td>{row["sarparast"]}</td>'
            f'<td>{_fa(int(row["two"]))}</td><td>{_fa(int(row["three"]))}</td>'
            f'<td>{_fa(int(row["units"]))}</td><td class="prize">{_num(row["prize_toman"])}</td></tr>')
    cols = 7
    body = "".join(rows) or f'<tr><td colspan="{cols}" class="empty">هنوز فاکتور مشمولی ثبت و وصول نشده است.</td></tr>'
    css = f"""@font-face {{font-family:Y;src:url(data:font/ttf;base64,{_b64(os.path.join(_FONTS, 'W_yekan.ttf'))}) format('truetype');font-weight:normal}}
    @font-face {{font-family:Y;src:url(data:font/ttf;base64,{_b64(os.path.join(_FONTS, 'W_yekan Bold.ttf'))}) format('truetype');font-weight:bold}}
    @font-face {{font-family:Y;src:local('Tahoma');font-weight:normal;unicode-range:U+0030-0039,U+06F0-06F9,U+0660-0669,U+066A-066C,U+0025,U+002B-002E,U+003A,U+2212}}
    @font-face {{font-family:Y;src:local('Tahoma Bold');font-weight:bold;unicode-range:U+0030-0039,U+06F0-06F9,U+0660-0669,U+066A-066C,U+0025,U+002B-002E,U+003A,U+2212}}
    body {{margin:0;font-family:Y,Tahoma,sans-serif;color:#232323}} .wrap {{width:1100px;padding-bottom:26px}}
    .band {{background:linear-gradient(135deg,#b4632b,#7a3b12);padding:30px;text-align:center;color:white}}
    .title {{font-size:30px;font-weight:bold}} .sub {{font-size:20px;margin-top:12px;color:#ffe6d2}}
    .pills {{display:flex;justify-content:center;gap:12px;margin-top:18px}} .pill {{background:#ffffff25;border:1px solid #ffffff70;border-radius:24px;padding:10px 20px}}
    .cards {{display:flex;gap:14px;margin:22px 30px 0}} .card {{flex:1;text-align:center;background:#fff6ef;border:1px solid #f0cfb5;border-radius:14px;padding:14px 8px;color:#7a3b12}}
    .card b {{display:block;font-size:24px;margin:6px}} .card small {{color:#a8673a}}
    .rule {{margin:16px 30px 0;padding:12px 16px;background:#fff8e6;border:1px solid #f3dc9b;border-radius:12px;color:#7a5a00;text-align:center}}
    table {{width:calc(100% - 60px);margin:18px 30px 0;border-collapse:collapse}} th {{background:#7a3b12;color:white;padding:12px 5px}}
    td {{text-align:center;padding:9px 5px;border-bottom:1px solid #f0e0d3}} td.name {{text-align:right;font-weight:bold}} td.prize {{font-weight:bold;color:#7a3b12}}
    .empty {{padding:24px;color:#8a7a66}} .foot {{margin:22px 30px 0;padding-top:12px;border-top:2px solid #b4632b;text-align:center;color:#7a3b12}}
    """
    logo = _b64(_LOGO_PATH)
    return f"""<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><style>{css}</style><body><div class="wrap"><header class="band">
    <div style="display:flex;align-items:center;justify-content:center;gap:16px"><div style="background:#fff;border-radius:14px;padding:7px 14px"><img style="height:46px;display:block" src="data:image/png;base64,{logo}"></div><div class="title">🎉 پاداش ویژه فروش امروز ۵۰۴۰ | ۱۹ آبان</div></div>
    <div class="sub">{PRODUCT_NAME}</div><div class="pills"><div class="pill">📅 {window}</div><div class="pill">{cutoff}</div></div></header>
    <section class="cards">{card_html}</section><div class="rule">{RULE}</div>
    <table><thead><tr><th>ردیف</th><th>کارشناس</th><th>سوپروایزر</th><th>سرپرست</th>
    <th>فاکتور دوعددی</th><th>فاکتور سه‌عددی</th><th>تعداد کل تونیک</th><th>پاداش (تومان)</th></tr></thead><tbody>{body}</tbody></table>
    <div class="foot">واحد سازنده گزارش: <b>واحد آنالیز گزارشات</b></div></div></body></html>"""


# ---- xlsx -------------------------------------------------------------------

_DARK, _LIGHT, _SOFT = "7A3B12", "B4632B", "FFF3EA"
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


def build_xlsx(report, path, heading):
    wb = Workbook()
    ws = wb.active
    ws.title = "کارشناسان"
    rows = [[int(r["position"]), r["کارشناس"], r["supervisor"], r["sarparast"], int(r["two"]),
             int(r["three"]), int(r["invoices"]), int(r["units"]),
             int(round(float(r["amount_toman"]))), int(r["prize_toman"])]
            for _, r in report["table"].iterrows()]
    headers = ["ردیف", "کارشناس", "سوپروایزر", "سرپرست", "فاکتور دوعددی", "فاکتور سه‌عددی",
               "تعداد کل فاکتور مشمول", "تعداد کل تونیک",
               "مبلغ فاکتورها (تومان)", "پاداش (تومان)"]
    totals = ["جمع", "", "", ""] + [sum(r[i] for r in rows) for i in range(4, 10)]
    _sheet(ws, heading, headers, rows, totals, {9, 10})

    ws = wb.create_sheet("فاکتورها")
    rows = [[i + 1, r["serial"], r["کارشناس"], r["supervisor"], int(r["two"]), int(r["three"]), int(r["units"]),
             int(round(float(r["amount_toman"]))), r["payment"], r["registered_at"], r["collected_at"],
             int(r["prize_toman"])]
            for i, (_, r) in enumerate(report["invoices"].iterrows())]
    headers = ["ردیف", "سریال فاکتور", "کارشناس", "سوپروایزر", "بسته دوعددی", "بسته سه‌عددی", "تعداد تونیک", "مبلغ فاکتور (تومان)",
               "نوع پرداخت", "تاریخ ثبت", "تاریخ وصول", "پاداش (تومان)"]
    totals = ["جمع", "", "", ""] + [sum(r[i] for r in rows) for i in range(4, 8)] + ["", "", "",
              sum(r[11] for r in rows)]
    _sheet(ws, f"{heading} - فاکتورهای مشمول", headers, rows, totals, {8, 12})
    wb.save(path)
    return path


# ---- render -----------------------------------------------------------------

def _caption(report):
    head = ("📌 نتیجه نهایی پاداش ویژه فروش امروز ۵۰۴۰ | ۱۹ آبان" if report["is_final"]
            else f"📊 پاداش ویژه فروش امروز ۵۰۴۰ | ۱۹ آبان - وضعیت {_when(report['slot_jdt'])}")
    return (f"{head}\n🧴 {PRODUCT_NAME}\n"
            f"🔹 فاکتور دوعددی: ۱۰۰,۰۰۰ تومان | 🔹 فاکتور سه‌عددی: ۱۵۰,۰۰۰ تومان\n"
            f"👥 کارشناسان مشمول: {_fa(report['experts_count'])} نفر | "
            f"💰 مجموع پاداش: {_num(report['total_prize_toman'])} تومان")


def render(report, reward_id, slot):
    stamp = report["slot_jdt"].strftime("%Y_%m_%d_%H%M")
    out_dir = os.path.join(_OUTPUT_DIR, stamp)
    os.makedirs(out_dir, exist_ok=True)
    pdf_path = os.path.join(out_dir, f"{_FILE_BASENAME}.pdf")
    render_html_to_pdf(_report_html(report), os.path.join(out_dir, f"{_FILE_BASENAME}.png"), pdf_path)
    xlsx_path = build_xlsx(report, os.path.join(out_dir, f"{_FILE_BASENAME}.xlsx"), TITLE)
    caption = _caption(report)
    return [
        OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=name, chat_user_id="",
                        contact=name, text=caption, image=path,
                        report_destination=True)
        for name in RECIPIENTS
        for path in (pdf_path, xlsx_path)
    ]
