from base64 import b64encode
from html import escape
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from Rewards._final_report_3nafar import _write_xlsx, exact_window, fa
from Senders.message import OutboundMessage
from core.reward_helpers import render_html_to_pdf

from .requirements import CAMPAIGN_END, CAMPAIGN_START

TITLE = "پاداش ویژه فروش کرم رفع فوری چین و چروک گلودی برای کارشناسان فروش ۵۰۴۰"
RULE = "پاداش هر بسته تک‌محصولی ۱۰۰٬۰۰۰ تومان و هر بسته دو‌محصولی ۱۵۰٬۰۰۰ تومان است."
CHANNELS = (
    "کانال گزارشات روتین",
    "2کانال گزارشات سرپرستان 5040",
    "2 کانال گزارشات سوپروایزران 5040",
    "کارشناسان فروش 5040",
)
HEADERS = ["کارشناس", "سوپروایزر", "سرپرست", "فاکتورهای مشمول", "بسته تک‌محصولی",
           "بسته دو‌محصولی", "پاداش (تومان)"]
OUTPUT_DIR = Path(__file__).parent / "outputs"
LOGO = OUTPUT_DIR.parent.parent / "padash-gelodi-5040-13-30aban" / "assets" / "logo_icon.png"
BLUE = "1C4FBF"


def amount(value):
    return fa(f"{value:,}").replace(",", "٬")


def channel_workbook(path, window, status, rows, totals, *, final=False):
    info = [("بازه پاداش", window), ("وضعیت داده", status), ("شرایط و مبلغ", RULE)]
    _write_xlsx(path, TITLE, info, HEADERS, rows, totals, {7}, final=final)
    workbook = load_workbook(path)
    try:
        sheet = workbook.active
        header_row = len(info) + 3
        edge = Side(style="thin", color="E3EAF6")
        border = Border(top=edge, bottom=edge, left=edge, right=edge)
        sheet["A1"].font = Font(name="Tahoma", bold=True, size=14, color=BLUE)
        sheet["A1"].fill = PatternFill("solid", fgColor="FFFFFF")
        for cell in sheet[header_row]:
            cell.fill = PatternFill("solid", fgColor=BLUE)
            cell.border = border
        for row in sheet.iter_rows(min_row=header_row + 1):
            for cell in row:
                cell.border = border
                if cell.column <= 3:
                    cell.alignment = Alignment(horizontal="right", vertical="center", wrap_text=True)
        for col, width in enumerate((32, 28, 22, 18, 19, 19, 20), 1):
            sheet.column_dimensions[get_column_letter(col)].width = width
        sheet.auto_filter.ref = f"A{header_row}:G{header_row + len(rows)}"
        workbook.save(path)
    finally:
        workbook.close()


def channel_reports(report, window, status, *, final=False):
    table = report["table"]
    rows = [
        [r.seller, r.supervisor, r.sarparast, int(r.invoices), int(r.singles),
         int(r.doubles), int(r.prize_toman)]
        for r in table.itertuples(index=False)
    ]
    totals = ["جمع", "", "", *(sum(row[col] for row in rows) for col in range(3, 7))]
    directory = OUTPUT_DIR / report["slot_jdt"].strftime("%Y_%m_%d_%H%M")
    directory.mkdir(parents=True, exist_ok=True)
    base = directory / ("پاداش نهایی گلودی ۵۰۴۰" if final else "گزارش پاداش فروش گلودی ۵۰۴۰")
    pdf, xlsx = base.with_suffix(".pdf"), base.with_suffix(".xlsx")
    channel_workbook(xlsx, window, status, rows, totals, final=final)

    header = "".join(f"<th>{escape(label)}</th>" for label in HEADERS)
    body = "".join(
        "<tr>" + "".join(f"<td>{amount(value) if isinstance(value, int) else escape(value)}</td>"
                         for value in row) + "</tr>"
        for row in rows
    ) or '<tr><td colspan="7">تا این نوبت فاکتور مشمول پاداش ثبت نشده است.</td></tr>'
    total = "".join(f"<td>{amount(value) if isinstance(value, int) else escape(value)}</td>"
                    for value in totals)
    logo = b64encode(LOGO.read_bytes()).decode("ascii")
    cards = "".join(
        f'<div class="card">{label}<b>{amount(value)}</b></div>'
        for label, value in (
            ("کارشناسان مشمول", len(rows)),
            ("فاکتورهای مشمول", totals[3]),
            ("بسته تک‌محصولی", totals[4]),
            ("بسته دو‌محصولی", totals[5]),
            ("مجموع پاداش (تومان)", totals[6]),
        )
    )
    html = f"""<!doctype html>
<html lang="fa" dir="rtl"><meta charset="utf-8">
<style>
body {{ margin:0; font:16px 'W_yekan', Tahoma, sans-serif; color:#232323; }}
.wrap {{ width:1100px; padding-bottom:26px; background:white; }}
.band {{ background:linear-gradient(135deg,#2f6fed,#1c4fbf); padding:30px; text-align:center; color:white; }}
.brand {{ display:flex; gap:16px; justify-content:center; align-items:center; }}
.brand img {{ height:46px; background:white; border-radius:14px; padding:7px 14px; }}
h1 {{ font-size:26px; margin:0; }}
.sub {{ font-size:20px; margin:12px 0 0; color:#dce9ff; }}
.pills {{ display:flex; justify-content:center; gap:12px; margin-top:18px; }}
.pill {{ background:#ffffff25; border:1px solid #ffffff70; border-radius:24px; padding:10px 20px; }}
.cards {{ display:flex; gap:14px; margin:22px 30px 0; }}
.card {{ flex:1; text-align:center; background:#f5f9ff; border:1px solid #cfe0fb; border-radius:14px; padding:14px 8px; color:#1c4fbf; }}
.card b {{ display:block; font-size:24px; margin-top:6px; }}
table {{ border-collapse:collapse; width:calc(100% - 60px); margin:18px 30px 0; }}
th {{ padding:12px 5px; background:#1c4fbf; color:white; }}
td {{ padding:9px 5px; border-bottom:1px solid #e3ebf7; text-align:center; }}
tbody tr:nth-child(odd) {{ background:#f5f9ff; }}
tbody td:first-child {{ text-align:right; }}
tfoot {{ background:#eff5fc; font-weight:bold; }}
footer {{ margin:22px 30px 0; padding-top:12px; border-top:2px solid #2f6fed; text-align:center; color:#1c4fbf; }}
</style>
<main class="wrap"><header class="band"><div class="brand"><img src="data:image/png;base64,{logo}" alt="۵۰۴۰">
<h1>{"پاداش نهایی گلودی ۵۰۴۰" if final else "گزارش جامع پاداش ویژه کارشناسان فروش ۵۰۴۰"}</h1></div>
<p class="sub">کرم رفع فوری چین و چروک گلودی</p>
<div class="pills"><span class="pill">{escape(window)}</span>
<span class="pill">{escape(status)}</span></div></header>
<section class="cards">{cards}</section><table><thead><tr>{header}</tr></thead>
<tbody>{body}</tbody><tfoot><tr>{total}</tr></tfoot></table>
<footer>واحد سازنده گزارش · <b>واحد آنالیز گزارشات</b></footer></main></html>"""
    png = base.with_suffix(".png")
    render_html_to_pdf(html, str(png), str(pdf), scale=2)
    png.unlink()
    return str(pdf), str(xlsx)


def render(report, reward_id, slot):
    window = exact_window(CAMPAIGN_START, CAMPAIGN_END)
    notice = (
        f"🎁 {TITLE}\n"
        f"{RULE}\n"
        f"ملاک پاداش، ثبت و وصول فاکتور کارتابلی {window} است."
    )
    final = report["period_end"] == CAMPAIGN_END
    if not final:
        notice += "\nاز این فرصت برای افزایش فروش و درآمد استفاده کنید."
    cutoff = fa(report["period_end"].strftime("%H:%M:%S"))
    status = f"عملکرد تا ساعت {cutoff}"

    def message(contact, text, image="", *, report_destination=False):
        return OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=contact,
                               chat_user_id="", contact=contact, text=text, image=image,
                               report_destination=report_destination)

    table = report["table"]
    files = channel_reports(report, window, status)
    caption = f"{TITLE}\nبازه پاداش {window}"
    messages = [
        message(contact, caption, path, report_destination=True)
        for contact in CHANNELS for path in files
    ]
    progress_by_seller = {row.seller: (row.singles, row.doubles, row.prize_toman)
                          for row in table.itertuples(index=False)}
    for seller in report["recipients"]:
        name = seller.split(" (", 1)[0]
        singles, doubles, prize = progress_by_seller.get(seller, (0, 0, 0))
        progress = (
            f"{status}\n"
            f"بسته تک‌محصولی {amount(singles)} عدد و بسته دو‌محصولی {amount(doubles)} عدد\n"
            f"پاداش شما تا این نوبت {amount(prize)} تومان"
        )
        messages.append(message(seller, f"سلام {name} عزیز\n\n{notice}\n\n{progress}"))
    return messages
