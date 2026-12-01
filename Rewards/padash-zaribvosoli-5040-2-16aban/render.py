"""
padash-zaribvosoli-5040-2-16aban/render.py

Copied from padash-zaribvosoli-hamkadeh-2-16aban/render.py (user 2026-10-24:
"اینم به جریان بزار" - same deliverables for the 5040 competition). Changed
here: 5040 blue palette/logo/titles, the 5040 recipient list, and عرفان زمانی
gets the PDF only (user: "اقای زمانی اکسل نمیخواد" - PDF_ONLY_RECIPIENTS).

No per-کارشناس report message. Every slot sends:

1. Comprehensive report to RECIPIENTS (کانال گزارشات روتین + the 5040
   channels + عرفان زمانی), PDF + xlsx per recipient, same caption:
     - PDF: logo header, window + data cut-off, summary cards, plan rules,
       tier table (current headcount + lowest ضریب وصولی holding each tier),
       then the top PDF_TOP_N ranking with rank change vs. the previous slot.
       Real multi-page PDF via page.pdf() (a full-page screenshot of a long
       table corrupts past Chromium's ~16k px limit - lesson from
       gozaresh-jame-padash-zaribvosoli-5040).
     - xlsx: EVERY ranked کارشناس (user: "اکسل باید کل کارشناسا باشه").
   5040 blue palette, same as the other 5040 comprehensive reports.

2. Congratulation message (user 2026-10-24: "فقط وقتی وارد صدر می‌شه") to a
   کارشناس who is in the top CONGRATS_TOP_N now AND was not in the previous
   slot's top CONGRATS_TOP_N - or moved up a tier inside it (4-10 -> 1-3).
   Staying put sends nothing. On the very first slot there is no previous
   table, so the whole top 10 counts as "entering".
   The first line must stay "سلام {name} عزیز ..." - Senders/send_message.py
   uses it as the delivery-confirmation signature.

contact = AAName, panel_user_id = AAName (CONTACT_OVERRIDES copied from
padash-zaribvosoli-5040-18-30mehr's CONTACT_NAME_CORRECTIONS - names checked
by hand in the messenger).

A failure building the report never blocks the congratulation messages and
vice versa.
"""

import base64
import logging
import os
import re

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from playwright.sync_api import sync_playwright

from Senders.message import OutboundMessage

from . import builder as _builder
from .builder import BASE_COMMISSION_PCT, REWARDED_COUNT, TIERS, final_commission_pct

logger = logging.getLogger(__name__)

RECIPIENTS = [
    "کانال گزارشات روتین",
    "2کانال گزارشات سرپرستان 5040",
    "2 کانال گزارشات سوپروایزران 5040",
    "کارشناسان فروش 5040",
    "عرفان زمانی (مدیر ارشد فروش)",
]
PDF_ONLY_RECIPIENTS = {"عرفان زمانی (مدیر ارشد فروش)"}

PDF_TOP_N = 100
CONGRATS_TOP_N = 10
# User 2026-10-25: no message to any کارشناس's private chat until further
# notice - congratulation messages are off; only the group/manager reports go.
SEND_CONGRATS = False

PLAN_NAME = "رقابت افزایش ضریب وصولی کارشناسان ۵۰۴۰"
_FILE_BASENAME = "گزارش جامع رقابت ضریب وصولی کارشناسان 5040"
WINDOW_TEXT = "۲ آبان ساعت ۱۶:۰۰ تا ۱۶ آبان ساعت ۲۳:۵۹"

CONTACT_OVERRIDES = {
    "حانیه الهیاری سوره RW": "حانیه اللهیاری سوره RW",
    "رومینا ابشاری VP": "رومینا آبشاری VP",
    "سیده مریم راجزی همدانی RW": "مریم راجزی همدانی RW",
    "شیوا سلطانی آقاگلی NP (تست)": "شیوا سلطانی آقاگلی NP",
    "مائده سالمی مشهور NP": "مائده سالمی مشهور VP",
    "ثمره حقگو RW1": "ثمره حقگو RW",
    "فاطمه موسوی RW1": "فاطمه موسوی RW",
    "نرگس مهتري علیائی RW": "نرگس مهتری علیائی RW",
}

_SLOT_CSV_RE = re.compile(r"^\d{4}_\d{2}_\d{2}_\d{4}\.csv$")

_HERE = os.path.dirname(os.path.abspath(__file__))
_LOGO_PATH = os.path.join(_HERE, "assets", "logo_icon.png")
_FONTS = r"C:\Windows\Fonts"
_DIGIT_RANGE = "U+0030-0039,U+06F0-06F9,U+0660-0669,U+066A-066C,U+0025,U+002B-002E,U+003A,U+2212"

_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
MONTH_NAMES = [
    "", "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]

_ACCENT = "#2f6fed"
_ACCENT_DARK = "#1c4fbf"
_BAND_BG = "#eef4ff"
_STRIPE_BG = "#f5f9ff"
# Row tint per tier (1-3 strongest ... 301-500 faintest); outside 500 = white.
_TIER_TINTS = ["#d6e6ff", "#e0ecff", "#e8f1ff", "#eef5ff", "#f3f8ff", "#f7faff", "#fbfcff"]
_MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}
_TIER_ICONS = ["🥇", "🥈", "🥉", "🏅", "⭐️", "⭐️", "⭐️"]


# ---- formatting -----------------------------------------------------------

def fa(x):
    return str(x).translate(_FA)


def _int(x):
    return fa(f"{int(round(x)):,}")


def _pct(value):
    s = f"{value:.2f}".rstrip("0").rstrip(".")
    return f"{fa(s)}٪"


def _mil(x):
    """میلیون تومان with one decimal (SPK's own unit)."""
    s = f"{x:,.1f}"
    if s.endswith(".0"):
        s = s[:-2]
    return fa(s)


def _when(jdt):
    return f"{fa(jdt.day)} {MONTH_NAMES[jdt.month]} ساعت {fa(jdt.strftime('%H:%M'))}"


def _tier_index(rank):
    for i, (last_rank, _) in enumerate(TIERS):
        if rank <= last_rank:
            return i
    return None


def _tier_ranges():
    """[(first_rank, last_rank, increase_pct), ...]"""
    out, first = [], 1
    for last_rank, inc in TIERS:
        out.append((first, last_rank, inc))
        first = last_rank + 1
    return out


# ---- previous slot ---------------------------------------------------------

def _previous_table(slot_jdt):
    """{name: (rank, final_commission_pct)} from the latest real slot table
    strictly before this slot, or None if this is the first report."""
    out_dir = _builder._OUTPUT_DIR
    current = f"{slot_jdt.strftime('%Y_%m_%d_%H%M')}.csv"
    try:
        names = sorted(f for f in os.listdir(out_dir) if _SLOT_CSV_RE.match(f) and f < current)
    except OSError:
        return None
    if not names:
        return None
    prev = pd.read_csv(os.path.join(out_dir, names[-1]), encoding="utf-8-sig")
    return {
        str(row["کارشناس"]).strip(): (int(row["rank"]), float(row["final_commission_pct"]))
        for _, row in prev.iterrows()
    }


def _change(prev, name, rank):
    """(plain text for xlsx, html for pdf)"""
    if prev is None:
        return "-", "<span class='same'>-</span>"
    if name not in prev:
        return "جدید", "<span class='new'>جدید</span>"
    diff = prev[name][0] - rank
    if diff > 0:
        return f"▲ {diff}", f"<span class='up'>▲ {fa(diff)}</span>"
    if diff < 0:
        return f"▼ {-diff}", f"<span class='down'>▼ {fa(-diff)}</span>"
    return "-", "<span class='same'>-</span>"


# ---- congratulation messages ----------------------------------------------

def _congrats_text(row, prev_entry, table, final):
    name = row["کارشناس"]
    rank = int(row["rank"])
    inc = row["increase_pct"]
    final_pct = row["final_commission_pct"]
    tier_up = prev_entry is not None and prev_entry[0] <= CONGRATS_TOP_N

    lines = [f"سلام {name} عزیز 🌸", "", f"🏆 **{PLAN_NAME}**", ""]
    if tier_up:
        lines.append(f"🎉 **تبریک! به بالاترین پله رقابت رسیدی و الان رتبه {fa(rank)} جدول هستی!** 👑")
    elif final:
        lines.append(f"🎉 **تبریک! رقابت رو با رتبه {fa(rank)} در جمع {fa(CONGRATS_TOP_N)} نفر برتر به پایان رسوندی!**")
    else:
        lines.append(f"🎉 **تبریک! وارد جمع {fa(CONGRATS_TOP_N)} نفر برتر رقابت شدی و الان رتبه {fa(rank)} جدول هستی!**")
    lines += [
        "",
        f"📈 **ضریب وصولی:** {_int(row['paid_coe'])}",
        f"⬆️ **افزایش پورسانت:** {_pct(inc)}",
        f"💰 **پورسانت نهایی:** {_pct(final_pct)} (پورسانت پایه: {_pct(BASE_COMMISSION_PCT)})",
        "",
    ]
    if final:
        lines.append("**دمت گرم، از تلاش و همراهیت سپاسگزاریم! 🙏**")
        return "\n".join(lines)

    top_last, top_inc = TIERS[0]
    if rank > top_last:
        held = table[table["rank"] <= top_last]
        target = float(held["paid_coe"].min()) if len(held) else None
        if target is not None:
            lines.append(
                f"🎯 با رسیدن ضریب وصولی به بیش از **{_int(target)}** می‌تونی به رتبه {fa(top_last)} "
                f"و پورسانت نهایی **{_pct(final_commission_pct(top_inc))}** برسی! 🚀"
            )
    else:
        lines.append("🎯 جایگاهت رو تا پایان رقابت حفظ کن تا این پورسانت برات قطعی بشه! 💪")
    lines += [
        "",
        "⏳ رقابت تا ۱۶ آبان ساعت ۲۳:۵۹ ادامه داره؛ با قدرت ادامه بده! 🔥",
    ]
    return "\n".join(lines)


def congrats_messages(report, reward_id, slot, prev):
    table = report["table"]
    out = []
    for _, row in table[table["rank"] <= CONGRATS_TOP_N].iterrows():
        name = row["کارشناس"]
        entry = None if prev is None else prev.get(name)
        if prev is not None and entry is not None and entry[0] <= CONGRATS_TOP_N:
            if not (row["final_commission_pct"] > entry[1]):
                continue  # already in the top 10, no tier change -> nothing new
        out.append(OutboundMessage(
            reward_id=reward_id, slot=slot, panel_user_id=name, chat_user_id="",
            contact=CONTACT_OVERRIDES.get(name, name),
            text=_congrats_text(row, entry, table, report["is_final"]),
        ))
    return out


# ---- PDF -------------------------------------------------------------------

_CSS = """
@font-face {{ font-family: 'Y'; src: url(data:font/ttf;base64,{reg}) format('truetype'); font-weight: normal; }}
@font-face {{ font-family: 'Y'; src: url(data:font/ttf;base64,{bold}) format('truetype'); font-weight: bold; }}
@font-face {{ font-family: 'Y'; src: local('Tahoma'); unicode-range: {rng}; font-weight: normal; }}
@font-face {{ font-family: 'Y'; src: local('Tahoma Bold'); unicode-range: {rng}; font-weight: bold; }}
@page {{ margin: 0; }}
body {{ margin: 0; font-family: 'Y', Tahoma, sans-serif; background: #ffffff; color: #232323; }}
.wrap {{ width: 1100px; background: #ffffff; padding-bottom: 22px; }}
.band {{ background: linear-gradient(135deg, {accent} 0%, {accent_dark} 100%); padding: 26px 40px 28px; text-align: center; }}
.top {{ display: flex; align-items: center; justify-content: center; gap: 14px; }}
.logo {{ background: #fff; border-radius: 16px; padding: 8px 16px; display: flex; align-items: center; box-shadow: 0 2px 8px rgba(0,0,0,.2); }}
.logo img {{ height: 40px; display: block; }}
.title {{ color: #fff; font-size: 29px; font-weight: bold; }}
.sub {{ color: #dce9ff; font-size: 17px; margin-top: 8px; font-weight: bold; }}
.pills {{ display: flex; justify-content: center; gap: 12px; margin-top: 16px; flex-wrap: wrap; }}
.pill {{ background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.45); border-radius: 30px; padding: 9px 22px; color: #fff; font-size: 15px; }}
.cards {{ display: flex; gap: 12px; margin: 20px 30px 0; }}
.card {{ flex: 1; border: 1px solid #cfe0fb; background: {band_bg}; border-radius: 14px; padding: 13px 8px; text-align: center; }}
.card .k {{ font-size: 13px; color: {accent_dark}; }}
.card .v {{ font-size: 23px; font-weight: bold; color: {accent_dark}; margin-top: 6px; }}
.card .u {{ font-size: 12px; color: #5b7fc7; }}
h3 {{ margin: 22px 30px 0; padding: 8px 14px; background: {band_bg}; border-right: 4px solid {accent}; border-radius: 6px; color: {accent_dark}; font-size: 17px; }}
.rules {{ margin: 10px 30px 0; padding: 12px 20px; border: 1px dashed #b9cff5; border-radius: 12px; font-size: 14px; line-height: 2; }}
.rules b {{ color: {accent_dark}; }}
table {{ width: calc(100% - 60px); margin: 10px 30px 0; border-collapse: collapse; }}
thead {{ display: table-header-group; }}
tr {{ page-break-inside: avoid; }}
thead th {{ background: {accent_dark}; color: #fff; font-size: 14px; padding: 10px 6px; }}
tbody td {{ font-size: 14px; padding: 7px 6px; text-align: center; border-bottom: 1px solid #e3ebf7; }}
td.name {{ text-align: right; padding-right: 12px; font-weight: bold; }}
td.pct {{ font-weight: bold; color: {accent_dark}; }}
.up {{ color: #1f8a4c; font-weight: bold; }}
.down {{ color: #c62828; font-weight: bold; }}
.new {{ color: #fff; background: #1f8a4c; border-radius: 8px; padding: 1px 8px; font-size: 12px; }}
.same {{ color: #9a8f8f; }}
.note {{ margin: 12px 30px 0; font-size: 13px; color: #6d5f62; text-align: center; }}
.foot {{ margin: 18px 30px 0; padding-top: 12px; border-top: 2px solid {accent}; text-align: center; font-size: 14px; color: {accent_dark}; }}
"""


def _b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def _cutoff_html(report):
    if report["is_final"]:
        return "📌 <b>نتیجه نهایی رقابت</b>"
    return f"🕒 داده‌ها تا: <b>{_when(report['period_end'])}</b>"


def _tier_rows_html(table):
    rows = []
    for i, (first, last, inc) in enumerate(_tier_ranges()):
        holders = table[(table["rank"] >= first) & (table["rank"] <= last)]
        min_coe = _int(holders["paid_coe"].min()) if len(holders) else "-"
        rows.append(
            f'<tr style="background:{_TIER_TINTS[i]}">'
            f'<td>{_TIER_ICONS[i]} {fa(first)} تا {fa(last)}</td>'
            f'<td>{_pct(inc)}</td><td class="pct">{_pct(final_commission_pct(inc))}</td>'
            f'<td><b>{fa(len(holders))}</b> نفر</td><td>{min_coe}</td></tr>')
    rest = table[table["rank"] > REWARDED_COUNT]
    rows.append(
        f'<tr><td>{fa(REWARDED_COUNT + 1)} به بعد</td><td>-</td><td>{_pct(BASE_COMMISSION_PCT)} (پایه)</td>'
        f'<td><b>{fa(len(rest))}</b> نفر</td><td>{_int(rest["paid_coe"].min()) if len(rest) else "-"}</td></tr>')
    return "".join(rows)


def _top_rows_html(table, prev):
    rows = []
    for _, r in table.head(PDF_TOP_N).iterrows():
        rank = int(r["rank"])
        tier = _tier_index(rank)
        bg = _TIER_TINTS[tier] if tier is not None else "#ffffff"
        _, change_html = _change(prev, r["کارشناس"], rank)
        rows.append(
            f'<tr style="background:{bg}">'
            f'<td>{_MEDALS.get(rank, "")} {fa(rank)}</td>'
            f'<td class="name">{r["کارشناس"]}</td>'
            f'<td><b>{_int(r["paid_coe"])}</b></td>'
            f'<td>{_mil(r["paid"])}</td>'
            f'<td>{_mil(r["cartable_paid"])}</td>'
            f'<td>{change_html}</td>'
            f'<td>{_pct(r["increase_pct"]) if r["increase_pct"] else "-"}</td>'
            f'<td class="pct">{_pct(r["final_commission_pct"])}</td></tr>')
    return "".join(rows) or '<tr><td colspan="8">هنوز کارشناسی ضریب وصولی ندارد.</td></tr>'


def _html(report, prev):
    table = report["table"]
    n = len(table)
    in_reward = min(n, REWARDED_COUNT)
    cards = [
        ("کارشناسان دارای ضریب وصولی", fa(n), "نفر"),
        ("مشمول افزایش پورسانت", fa(in_reward), f"نفر (از {fa(REWARDED_COUNT)})"),
        ("ضریب وصولی نفر اول", _int(table["paid_coe"].iat[0]) if n else "-", ""),
        ("مجموع وصولی کل کارشناسان رتبه‌بندی‌شده", _mil(table["paid"].sum()), "میلیون تومان"),
    ]
    cards_html = "".join(
        f'<div class="card"><div class="k">{k}</div><div class="v">{v}</div><div class="u">{u}</div></div>'
        for k, v, u in cards)

    css = _CSS.format(
        reg=_b64(os.path.join(_FONTS, "W_yekan.ttf")),
        bold=_b64(os.path.join(_FONTS, "W_yekan Bold.ttf")),
        rng=_DIGIT_RANGE, accent=_ACCENT, accent_dark=_ACCENT_DARK,
        band_bg=_BAND_BG, stripe_bg=_STRIPE_BG,
    )
    top_title = (f"جدول {fa(PDF_TOP_N)} کارشناس برتر" if n > PDF_TOP_N
                 else "جدول رتبه‌بندی کارشناسان")
    return f"""<!DOCTYPE html><html dir="rtl" lang="fa"><head><meta charset="utf-8"><style>{css}</style></head>
<body><div class="wrap">
  <div class="band">
    <div class="top"><div class="logo"><img src="data:image/png;base64,{_b64(_LOGO_PATH)}"></div>
      <div class="title">گزارش جامع رقابت افزایش ضریب وصولی کارشناسان ۵۰۴۰ 🏆</div></div>
    <div class="sub">رتبه‌بندی بر اساس ضریب وصولی - {fa(REWARDED_COUNT)} کارشناس برتر مشمول افزایش پورسانت</div>
    <div class="pills"><div class="pill">📅 بازه رقابت: <b>{WINDOW_TEXT}</b></div>
      <div class="pill">{_cutoff_html(report)}</div></div>
  </div>
  <div class="cards">{cards_html}</div>
  <h3>📋 شرح طرح</h3>
  <div class="rules">
    • کارشناسان بر اساس <b>بالاترین ضریب وصولی</b> در بازه اجرای طرح رتبه‌بندی می‌شوند؛ ضریب وصولی بالاتر = رتبه بهتر = پورسانت بیشتر.<br>
    • <b>پورسانت پایه {_pct(BASE_COMMISSION_PCT)}</b> است و <b>{fa(REWARDED_COUNT)} کارشناس برتر</b> طبق جدول پله‌ها افزایش پورسانت می‌گیرند.<br>
    • در صورت برابری ضریب وصولی، ابتدا <b>وصولی کل</b> و سپس <b>وصولی کارتابلی</b> بیشتر رتبه بهتر می‌گیرد (رتبه تکراری نداریم).<br>
    • رتبه‌ها تا پایان طرح ({WINDOW_TEXT.split(" تا ")[1]}) قطعی نیستند و با هر وصول جابه‌جا می‌شوند.
  </div>
  <h3>🎯 پله‌های افزایش پورسانت و وضعیت فعلی</h3>
  <table><thead><tr><th>رتبه</th><th>افزایش پورسانت</th><th>پورسانت نهایی</th><th>تعداد فعلی</th>
    <th>کمترین ضریب وصولی در این پله</th></tr></thead>
  <tbody>{_tier_rows_html(table)}</tbody></table>
  <h3>🏅 {top_title}</h3>
  <table><thead><tr><th>رتبه</th><th>کارشناس</th><th>ضریب وصولی</th><th>وصولی کل<br>(میلیون تومان)</th>
    <th>وصولی کارتابلی<br>(میلیون تومان)</th><th>تغییر رتبه</th><th>افزایش پورسانت</th><th>پورسانت نهایی</th></tr></thead>
  <tbody>{_top_rows_html(table, prev)}</tbody></table>
  <div class="note">تغییر رتبه نسبت به گزارش قبلی است. لیست کامل همه‌ی {fa(n)} کارشناس در فایل اکسل پیوست آمده است.</div>
  <div class="foot">واحد سازنده گزارش: <b>واحد آنالیز گزارشات</b></div>
</div></body></html>"""


def _build_pdf(report, prev, pdf_path):
    html = _html(report, prev)
    with open(os.path.splitext(pdf_path)[0] + ".html", "w", encoding="utf-8") as f:
        f.write(html)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        try:
            page = browser.new_page(viewport={"width": 1100, "height": 1000})
            page.set_content(html)
            page.pdf(path=pdf_path, width="1100px", height="1550px", print_background=True,
                     margin={"top": "18px", "right": "0", "bottom": "18px", "left": "0"})
        finally:
            browser.close()
    return pdf_path


# ---- xlsx ------------------------------------------------------------------

def _extra_toman(r):
    """مبلغ مازاد بر پورسانت (user 2026-10-24): what the rank tier adds on top
    of the base commission - وصولی کل (میلیون تومان -> تومان) × (final - base)%,
    same definition as padash-zaribvosoli-5040-18-30mehr's «پاداش مازاد»."""
    extra_pct = float(r["final_commission_pct"]) - BASE_COMMISSION_PCT
    return int(round(float(r["paid"]) * 1_000_000 * extra_pct / 100))


def _build_xlsx(report, prev, xlsx_path):
    table = report["table"]
    wb = Workbook()
    ws = wb.active
    ws.title = "رتبه‌بندی کامل"
    ws.sheet_view.rightToLeft = True

    accent = PatternFill("solid", fgColor=_ACCENT_DARK.lstrip("#"))
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin = Side(style="thin", color="E3EBF7")
    border = Border(top=thin, bottom=thin, left=thin, right=thin)

    # سوپروایزر: Excel only, not in the PDF (user 2026-10-27)
    headers = ["رتبه", "کارشناس", "سوپروایزر", "ضریب وصولی", "وصولی کل (میلیون تومان)",
               "وصولی کارتابلی (میلیون تومان)", "تغییر رتبه", "افزایش پورسانت (%)", "پورسانت نهایی (%)",
               "مبلغ مازاد بر پورسانت (تومان)"]
    cutoff = "نتیجه نهایی رقابت" if report["is_final"] else f"داده‌ها تا: {_when(report['period_end'])}"
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    ws.cell(row=1, column=1, value=_FILE_BASENAME).font = Font(bold=True, size=14, color=_ACCENT_DARK.lstrip("#"))
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
    ws.cell(row=2, column=1, value=f"بازه رقابت: {WINDOW_TEXT}  |  {cutoff}  |  {len(table)} کارشناس")
    for r in (1, 2):
        ws.cell(row=r, column=1).alignment = center

    header_row = 4
    for col, h in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=col, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = accent
        c.alignment = center
        c.border = border

    for i, (_, r) in enumerate(table.iterrows(), start=header_row + 1):
        rank = int(r["rank"])
        change_text, _ = _change(prev, r["کارشناس"], rank)
        values = [rank, r["کارشناس"], r.get("supervisor", "") or "", round(float(r["paid_coe"]), 2), round(float(r["paid"]), 3),
                  round(float(r["cartable_paid"]), 3), change_text,
                  float(r["increase_pct"]), float(r["final_commission_pct"]), _extra_toman(r)]
        tier = _tier_index(rank)
        fill = PatternFill("solid", fgColor=_TIER_TINTS[tier].lstrip("#")) if tier is not None else None
        for col, val in enumerate(values, start=1):
            c = ws.cell(row=i, column=col, value=val)
            c.alignment = center
            c.border = border
            if fill:
                c.fill = fill
        for col in (2, 3):
            ws.cell(row=i, column=col).alignment = Alignment(horizontal="right", vertical="center")
        ws.cell(row=i, column=len(headers)).number_format = "#,##0"

    widths = [8, 30, 26, 14, 22, 26, 12, 18, 16, 24]
    for col, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col)].width = w
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(len(headers))}{header_row + len(table)}"

    tiers = wb.create_sheet("پله‌ها")
    tiers.sheet_view.rightToLeft = True
    for col, h in enumerate(["از رتبه", "تا رتبه", "افزایش پورسانت (%)", "پورسانت نهایی (%)", "تعداد فعلی"], start=1):
        c = tiers.cell(row=1, column=col, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = accent
        c.alignment = center
    for i, (first, last, inc) in enumerate(_tier_ranges(), start=2):
        count = int(((table["rank"] >= first) & (table["rank"] <= last)).sum())
        for col, val in enumerate([first, last, inc, final_commission_pct(inc), count], start=1):
            tiers.cell(row=i, column=col, value=val).alignment = center
    for col in range(1, 6):
        tiers.column_dimensions[get_column_letter(col)].width = 18

    wb.save(xlsx_path)
    return xlsx_path


def _caption(report):
    if report["is_final"]:
        return f"{_FILE_BASENAME} - نتیجه نهایی ({WINDOW_TEXT})"
    return f"{_FILE_BASENAME} - وضعیت تا {_when(report['period_end'])}"


def build_report_files(report, prev):
    out_dir = os.path.join(_builder._OUTPUT_DIR, "report", report["slot_jdt"].strftime("%Y_%m_%d_%H%M"))
    os.makedirs(out_dir, exist_ok=True)
    pdf_path = _build_pdf(report, prev, os.path.join(out_dir, f"{_FILE_BASENAME}.pdf"))
    xlsx_path = _build_xlsx(report, prev, os.path.join(out_dir, f"{_FILE_BASENAME}.xlsx"))
    return pdf_path, xlsx_path


def render(report, reward_id, slot):
    prev = _previous_table(report["slot_jdt"])
    messages = []

    try:
        pdf_path, xlsx_path = build_report_files(report, prev)
        caption = _caption(report)
        for name in RECIPIENTS:
            paths = (pdf_path,) if name in PDF_ONLY_RECIPIENTS else (pdf_path, xlsx_path)
            for path in paths:
                messages.append(OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=name,
                                                chat_user_id="", contact=name, text=caption, image=path,
                                                report_destination=True))
    except Exception:
        logger.exception("'%s': comprehensive report failed - congratulation messages still go out", reward_id)

    if not SEND_CONGRATS:
        return messages

    try:
        messages += congrats_messages(report, reward_id, slot, prev)
    except Exception:
        logger.exception("'%s': congratulation messages failed", reward_id)

    return messages
