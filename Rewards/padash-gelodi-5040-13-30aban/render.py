"""Personal progress messages, plus a PDF (top 40) and a complete Excel
(every ranked کارشناس) for the routine 5040 chats - both files carry a
caption with the reward, the prizes and the window (user 1405/08/18)."""

import base64
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from core.reward_helpers import render_html_to_pdf
from Senders.message import OutboundMessage

from .builder import TIERS

ROUTINE_RECIPIENTS = [
    "کانال گزارشات روتین",
    "2کانال گزارشات سرپرستان 5040",
    "2 کانال گزارشات سوپروایزران 5040",
    "کارشناسان فروش 5040",
]
_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs")
_LOGO_PATH = os.path.join(_HERE, "assets", "logo_icon.png")
_FONTS = r"C:\Windows\Fonts"
_FILE_BASENAME = "گزارش پاداش ویژه کرم رفع فوری چین و چروک گلودی کارشناسان 5040"
_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_MONTHS = ["", "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
_COLORS = {1: "#d6e6ff", 2: "#e0ecff", 3: "#e8f1ff", 4: "#eef5ff", 5: "#f3f8ff", 6: "#f7faff", 7: "#fbfcff"}
_MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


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


def _report_html(report):
    table = report["table"]
    prized = table[table["tier"] > 0]
    window = (f"بازه اجرای طرح: <b>{_when(report['period_start'])} تا "
              f"{_when(report['campaign_end'], seconds=True)}</b>")
    cutoff = ("📌 <b>نتیجه نهایی طرح</b>" if report["is_final"]
              else f"🕒 داده‌ها تا: <b>{_when(report['period_end'])}</b>")
    cards = [
        ("تعداد کل فاکتورهای وصولی کارتابلی", _num(report["total_invoices"]), "فاکتور"),
        ("کارشناسان دارای فاکتور واجد شرایط", _num(len(table)), "نفر"),
        ("مبلغ کل فاکتورها", _num(report["total_amount_toman"]), "تومان"),
        ("مجموع پاداش نفرات برتر", _num(prized["prize_toman"].sum()), "تومان"),
    ]
    card_html = "".join(f'<div class="card"><div>{k}</div><b>{v}</b><small>{u}</small></div>' for k, v, u in cards)
    rows = []
    for _, row in prized.iterrows():
        pos = int(row["position"])
        rows.append(
            f'<tr style="background:{_COLORS[int(row["tier"])]}">'
            f'<td>{_MEDALS.get(pos, "")} {_fa(pos)}</td><td>{_fa(int(row["tier"]))}</td>'
            f'<td class="name">{row["کارشناس"]}</td><td>{row["supervisor"]}</td><td>{row["sarparast"]}</td>'
            f'<td><b>{_fa(int(row["invoices"]))}</b></td><td>{_num(row["amount_toman"])}</td>'
            f'<td class="prize">{_num(row["prize_toman"])}</td></tr>')
    body = "".join(rows) or '<tr><td colspan="8" class="empty">هنوز فاکتور واجد شرایطی ثبت نشده است.</td></tr>'
    css = f"""@font-face {{font-family:Y;src:url(data:font/ttf;base64,{_b64(os.path.join(_FONTS, 'W_yekan.ttf'))}) format('truetype');font-weight:normal}}
    @font-face {{font-family:Y;src:url(data:font/ttf;base64,{_b64(os.path.join(_FONTS, 'W_yekan Bold.ttf'))}) format('truetype');font-weight:bold}}
    @font-face {{font-family:Y;src:local('Tahoma');unicode-range:U+0030-0039,U+06F0-06F9,U+0660-0669,U+066A-066C,U+0025,U+002B-002E,U+003A,U+2212}}
    body {{margin:0;font-family:Y,Tahoma,sans-serif;color:#232323}} .wrap {{width:1100px;padding-bottom:26px}}
    .band {{background:linear-gradient(135deg,#2f6fed,#1c4fbf);padding:30px;text-align:center;color:white}}
    .title {{font-size:30px;font-weight:bold}} .sub {{font-size:20px;margin-top:12px;color:#dce9ff}}
    .pills {{display:flex;justify-content:center;gap:12px;margin-top:18px}} .pill {{background:#ffffff25;border:1px solid #ffffff70;border-radius:24px;padding:10px 20px}}
    .cards {{display:flex;gap:14px;margin:22px 30px 0}} .card {{flex:1;text-align:center;background:#f5f9ff;border:1px solid #cfe0fb;border-radius:14px;padding:14px 8px;color:#1c4fbf}}
    .card b {{display:block;font-size:24px;margin:6px}} .card small {{color:#5b7fc7}}
    table {{width:calc(100% - 60px);margin:18px 30px 0;border-collapse:collapse}} th {{background:#1c4fbf;color:white;padding:12px 5px}}
    td {{text-align:center;padding:9px 5px;border-bottom:1px solid #e3ebf7}} td.name {{text-align:right;font-weight:bold}} td.prize {{font-weight:bold;color:#1c4fbf}}
    .empty {{padding:24px;color:#8a7a66}} .foot {{margin:22px 30px 0;padding-top:12px;border-top:2px solid #2f6fed;text-align:center;color:#1c4fbf}}
    """
    logo = _b64(_LOGO_PATH)
    return f"""<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><style>{css}</style><body><div class="wrap"><header class="band">
    <div style="display:flex;align-items:center;justify-content:center;gap:16px"><div style="background:#fff;border-radius:14px;padding:7px 14px"><img style="height:46px;display:block" src="data:image/png;base64,{logo}"></div><div class="title">گزارش جامع پاداش ویژه کارشناسان فروش ۵۰۴۰ 🏆</div></div>
    <div class="sub">کرم رفع فوری چین و چروک گلودی</div><div class="pills"><div class="pill">📅 {window}</div><div class="pill">{cutoff}</div></div></header>
    <section class="cards">{card_html}</section><table><thead><tr><th>جایگاه</th><th>رتبه پاداش</th><th>کارشناس</th><th>سوپروایزر</th><th>سرپرست</th>
    <th>تعداد فاکتور</th><th>مبلغ فاکتورها (تومان)</th><th>پاداش (تومان)</th></tr></thead><tbody>{body}</tbody></table>
    <div class="foot">واحد سازنده گزارش: <b>واحد آنالیز گزارشات</b></div></div></body></html>"""


def _display_name(value):
    return str(value).split(" (", 1)[0].strip()


_TITLE = "پاداش ویژه کرم رفع فوری چین و چروک گلودی کارشناسان فروش 5040"
_RULE = "ملاک: تعداد فاکتورهای وصولی کارتابلی حاوی کرم گلودی؛ در تساوی، مبلغ فاکتورها"


def _prizes_text():
    parts = []
    for first, last, _, prize in TIERS:
        who = f"نفر {_fa(first)}" if first == last else f"نفرات {_fa(first)} تا {_fa(last)}"
        parts.append(f"{who}: {_num(prize)} تومان")
    return "، ".join(parts)


def _window_text(report):
    return f"{_when(report['period_start'])} تا {_when(report['campaign_end'], seconds=True)}"


def _caption(report):
    status = ("📌 نتیجه نهایی پاداش" if report["is_final"]
              else f"🕒 داده‌ها تا: {_when(report['period_end'])}")
    return "\n".join([
        f"🏆 {_TITLE}",
        f"📅 بازه پاداش: {_window_text(report)}",
        f"🎁 پاداش: {_prizes_text()}",
        f"🎯 {_RULE}",
        status,
        "📎 PDF: ۴۰ نفر برتر مشمول پاداش | اکسل: لیست کامل همه کارشناسان",
    ])


def _build_xlsx(report, path):
    table = report["table"]
    wb = Workbook()
    ws = wb.active
    ws.title = "گزارش کامل"
    ws.sheet_view.rightToLeft = True
    dark = PatternFill("solid", fgColor="1C4FBF")
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    right = Alignment(horizontal="right", vertical="center", wrap_text=True)
    thin = Side(style="thin", color="E3EAF6")
    border = Border(top=thin, bottom=thin, left=thin, right=thin)

    # «سوپروایزر» right after the name - Excel only (standing user rule)
    headers = ["جایگاه", "کارشناس", "سوپروایزر", "سرپرست", "تعداد فاکتور وصولی کارتابلی",
               "مبلغ فاکتورها (تومان)", "رتبه پاداش", "پاداش (تومان)"]
    n = len(headers)
    status = "نتیجه نهایی پاداش" if report["is_final"] else f"داده‌ها تا: {_when(report['period_end'])}"
    info = [
        (_TITLE, Font(bold=True, size=14, color="1C4FBF")),
        (f"بازه پاداش: {_window_text(report)}  |  {status}", Font(bold=True)),
        (f"پاداش: {_prizes_text()}", Font()),
        (f"{_RULE}  |  {_fa(len(table))} کارشناس دارای فاکتور واجد شرایط", Font()),
    ]
    for r, (text, font) in enumerate(info, start=1):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=n)
        c = ws.cell(row=r, column=1, value=text)
        c.font, c.alignment = font, center
        ws.row_dimensions[r].height = 22 if len(text) < 110 else 40

    header_row = len(info) + 2
    for col, h in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=col, value=h)
        c.font, c.fill, c.alignment, c.border = Font(bold=True, color="FFFFFF"), dark, center, border
    ws.row_dimensions[header_row].height = 32

    for i, (_, r) in enumerate(table.iterrows(), start=header_row + 1):
        tier = int(r["tier"])
        values = [int(r["position"]), r["کارشناس"], r["supervisor"], r["sarparast"], int(r["invoices"]),
                  int(round(float(r["amount_toman"]))), tier if tier else "-", int(r["prize_toman"])]
        fill = PatternFill("solid", fgColor=_COLORS[tier].lstrip("#")) if tier else None
        for col, val in enumerate(values, start=1):
            c = ws.cell(row=i, column=col, value=val)
            c.alignment, c.border = (right if col in (2, 3, 4) else center), border
            if fill:
                c.fill = fill
            if col in (6, 8):
                c.number_format = "#,##0"

    total_row = header_row + len(table) + 1
    totals = ["جمع", "", "", "", int(table["invoices"].sum()), int(round(float(table["amount_toman"].sum()))),
              "", int(table["prize_toman"].sum())]
    for col, val in enumerate(totals, start=1):
        c = ws.cell(row=total_row, column=col, value=val)
        c.font, c.alignment, c.border = Font(bold=True), center, border
        c.fill = PatternFill("solid", fgColor="EFF5FC")
        if col in (6, 8):
            c.number_format = "#,##0"

    for col, w in enumerate([9, 30, 28, 18, 16, 20, 11, 16], start=1):
        ws.column_dimensions[get_column_letter(col)].width = w
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(n)}{header_row + len(table)}"
    wb.save(path)
    return path


def render(report, reward_id, slot):
    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    stamp = report["slot_jdt"].strftime("%Y_%m_%d_%H%M")
    out_dir = os.path.join(_OUTPUT_DIR, stamp)
    os.makedirs(out_dir, exist_ok=True)
    pdf_path = os.path.join(out_dir, f"{_FILE_BASENAME}.pdf")
    render_html_to_pdf(_report_html(report), os.path.join(out_dir, f"{_FILE_BASENAME}.png"), pdf_path)

    messages = []
    for _, row in report["table"][report["table"]["prize_toman"] > 0].iterrows():
        text = "\n".join([
            f"سلام {_display_name(row['کارشناس'])} عزیز 🌸", "",
            "✨ پاداش ویژه کرم رفع فوری چین و چروک گلودی کارشناسان فروش 5040",
            f"وضعیت تا {_fa(report['slot_jdt'].day)} آبان ساعت {_fa(report['slot_jdt'].strftime('%H:%M'))}:",
            f"تعداد فاکتورهای وصولی کارتابلی حاوی کرم رفع چین و چروک گلودی: {_fa(int(row['invoices']))}",
            f"جایگاه فعلی: نفر {_fa(int(row['position']))}",
            f"پاداش فعلی: {_num(row['prize_toman'])} تومان",
            "ملاک: تعداد فاکتورهای وصولی کارتابلی حاوی کرم رفع چین و چروک گلودی؛ در تساوی، مبلغ فاکتورها.",
        ])
        messages.append(OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=row["کارشناس"],
                                        chat_user_id="", contact=row["کارشناس"], text=text))
    xlsx_path = _build_xlsx(report, os.path.join(out_dir, f"{_FILE_BASENAME}.xlsx"))
    caption = _caption(report)
    for recipient in ROUTINE_RECIPIENTS:
        for path in (pdf_path, xlsx_path):
            messages.append(OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=recipient,
                                            chat_user_id="", contact=recipient, text=caption, image=path,
                                            report_destination=True))
    return messages
