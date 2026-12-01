"""
padash-zaribvosoli-5040-17-30aban/render.py

Copied from padash-zaribvosoli-hamkadeh-17-30aban/render.py (user 2026-11-08:
same competition for 5040) - only recipients, names and palette differ.

User 2026-11-08 (1405/08/17). Every slot sends the comprehensive report to
the 4 5040 channels in RECIPIENTS, two files per channel, same caption:
  - PDF: logo header, window + data cut-off, summary cards, plan rules,
    tier table (headcount + lowest ضریب holding each tier), then the
    REWARDED_COUNT ranked people with the scenario's full-report columns.
    Real multi-page PDF via page.pdf() (a full-page screenshot of a long
    table corrupts past Chromium's ~16k px limit).
  - xlsx: EVERY active کارشناس (ranked first, then the ones under the
    30-million floor), with «سوپروایزر» right after the name (Excel only).

Full-report columns (scenario «گزارش روزانه کامل»): نام کارشناس | رتبه |
ضریب | وصولی کارتابلی | وضعیت عبور از کف | درصد پاداش | پورسانت عادی |
پورسانت با پاداش | درآمد اضافه | فاصله تا پله بعدی; plus تغییر رتبه vs the
previous slot. Every file carries the scenario's footer DISCLAIMER.

5040 blue palette, same as the other 5040 comprehensive reports.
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
from .builder import (BASE_COMMISSION_PCT, MIN_CARTABLE_MILLION, REWARDED_COUNT, TIERS,
                      distance_to_next_tier, final_commission_pct, has_rank, tier_index)

logger = logging.getLogger(__name__)

RECIPIENTS = [
    "کانال گزارشات روتین",
    "2کانال گزارشات سرپرستان 5040",
    "2 کانال گزارشات سوپروایزران 5040",
    "کارشناسان فروش 5040",
]

PLAN_NAME = "رقابت ویژه ضریب وصولی کارشناسان ۵۰۴۰"
_FILE_BASENAME = "گزارش جامع رقابت ضریب وصولی کارشناسان 5040"
WINDOW_TEXT = "۱۷ آبان تا پایان روز ۳۰ آبان"
DISCLAIMER = "رتبه و مبلغ پاداش برآوردی است و تا پایان مسابقه با تغییر ضریب وصولی می‌تواند تغییر کند."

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
# Row tint per tier (rank 1 strongest ... 161-250 faintest); unranked = white.
_TIER_TINTS = ["#cfe0ff", "#d6e6ff", "#e0ecff", "#e8f1ff", "#eef5ff", "#f3f8ff", "#f7faff", "#fbfcff"]
_MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}
_TIER_ICONS = ["🥇", "🥈", "🏅", "⭐️", "⭐️", "🔹", "🔸", "🔸"]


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


def _tier_ranges():
    """[(first_rank, last_rank, increase_pct), ...]"""
    out, first = [], 1
    for last_rank, inc in TIERS:
        out.append((first, last_rank, inc))
        first = last_rank + 1
    return out


def _rank_range_text(first, last):
    return fa(first) if first == last else f"{fa(first)} تا {fa(last)}"


def _next_tier_text(rank):
    d = distance_to_next_tier(rank)
    if not has_rank(rank):
        return "-"
    if d is None:
        return "صدر جدول"
    if tier_index(rank) is None:
        return f"{d} رتبه تا ورود به {REWARDED_COUNT} نفر"
    return f"{d} رتبه"


# ---- previous slot ---------------------------------------------------------

def _previous_ranks(slot_jdt):
    """{name: rank or None} from the latest slot table strictly before this
    slot, or None if this is the first report."""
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
        str(row["کارشناس"]).strip(): (int(row["rank"]) if has_rank(row["rank"]) else None)
        for _, row in prev.iterrows()
    }


def _change(prev, name, rank):
    """(plain text for xlsx, html for pdf)"""
    if prev is None or not has_rank(rank):
        return "-", "<span class='same'>-</span>"
    rank = int(rank)
    if prev.get(name) is None:
        return "جدید", "<span class='new'>جدید</span>"
    diff = prev[name] - rank
    if diff > 0:
        return f"▲ {diff}", f"<span class='up'>▲ {fa(diff)}</span>"
    if diff < 0:
        return f"▼ {-diff}", f"<span class='down'>▼ {fa(-diff)}</span>"
    return "-", "<span class='same'>-</span>"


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
.sub {{ color: #e3edff; font-size: 17px; margin-top: 8px; font-weight: bold; }}
.pills {{ display: flex; justify-content: center; gap: 12px; margin-top: 16px; flex-wrap: wrap; }}
.pill {{ background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.45); border-radius: 30px; padding: 9px 22px; color: #fff; font-size: 15px; }}
.cards {{ display: flex; gap: 12px; margin: 20px 30px 0; }}
.card {{ flex: 1; border: 1px solid #c9dafb; background: {band_bg}; border-radius: 14px; padding: 13px 8px; text-align: center; }}
.card .k {{ font-size: 13px; color: {accent_dark}; }}
.card .v {{ font-size: 23px; font-weight: bold; color: {accent_dark}; margin-top: 6px; }}
.card .u {{ font-size: 12px; color: #5f78a8; }}
h3 {{ margin: 22px 30px 0; padding: 8px 14px; background: {band_bg}; border-right: 4px solid {accent}; border-radius: 6px; color: {accent_dark}; font-size: 17px; }}
.rules {{ margin: 10px 30px 0; padding: 12px 20px; border: 1px dashed #b6cbf3; border-radius: 12px; font-size: 14px; line-height: 2; }}
.rules b {{ color: {accent_dark}; }}
table {{ width: calc(100% - 60px); margin: 10px 30px 0; border-collapse: collapse; }}
thead {{ display: table-header-group; }}
tr {{ page-break-inside: avoid; }}
thead th {{ background: {accent_dark}; color: #fff; font-size: 13px; padding: 9px 4px; }}
tbody td {{ font-size: 13px; padding: 6px 4px; text-align: center; border-bottom: 1px solid #e3eaf6; }}
td.name {{ text-align: right; padding-right: 10px; font-weight: bold; }}
td.pct {{ font-weight: bold; color: {accent_dark}; }}
.up {{ color: #1f8a4c; font-weight: bold; }}
.down {{ color: #c62828; font-weight: bold; }}
.new {{ color: #fff; background: #1f8a4c; border-radius: 8px; padding: 1px 8px; font-size: 12px; }}
.same {{ color: #9a8f8f; }}
.ok {{ color: #1f8a4c; font-weight: bold; }}
.note {{ margin: 12px 30px 0; font-size: 13px; color: #6d5f62; text-align: center; }}
.disc {{ margin: 14px 30px 0; padding: 10px 16px; background: #fff8e6; border: 1px solid #f3d58a; border-radius: 10px; font-size: 14px; color: #6b5200; text-align: center; font-weight: bold; }}
.foot {{ margin: 18px 30px 0; padding-top: 12px; border-top: 2px solid {accent}; text-align: center; font-size: 14px; color: {accent_dark}; }}
"""


def _b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def _cutoff_html(report):
    if report["is_final"]:
        return "📌 <b>نتیجه نهایی رقابت</b>"
    return f"🕒 داده‌ها تا: <b>{_when(report['period_end'])}</b>"


def _ranked(table):
    return table[table["rank"].apply(has_rank)]


def _tier_rows_html(table):
    ranked = _ranked(table)
    rows = []
    for i, (first, last, inc) in enumerate(_tier_ranges()):
        holders = ranked[(ranked["rank"] >= first) & (ranked["rank"] <= last)]
        min_coe = _int(holders["paid_coe"].min()) if len(holders) else "-"
        rows.append(
            f'<tr style="background:{_TIER_TINTS[i]}">'
            f'<td>{_TIER_ICONS[i]} {_rank_range_text(first, last)}</td>'
            f'<td>{_pct(inc)}</td><td class="pct">{_pct(final_commission_pct(inc))}</td>'
            f'<td><b>{fa(len(holders))}</b> نفر</td><td>{min_coe}</td></tr>')
    rest = ranked[ranked["rank"] > REWARDED_COUNT]
    rows.append(
        f'<tr><td>{fa(REWARDED_COUNT + 1)} به بعد</td><td>-</td><td>{_pct(BASE_COMMISSION_PCT)} (پایه)</td>'
        f'<td><b>{fa(len(rest))}</b> نفر</td><td>{_int(rest["paid_coe"].min()) if len(rest) else "-"}</td></tr>')
    return "".join(rows)


def _top_rows_html(table, prev):
    ranked = _ranked(table)
    rows = []
    for _, r in ranked[ranked["rank"] <= REWARDED_COUNT].iterrows():
        rank = int(r["rank"])
        tier = tier_index(rank)
        bg = _TIER_TINTS[tier] if tier is not None else "#ffffff"
        _, change_html = _change(prev, r["کارشناس"], rank)
        rows.append(
            f'<tr style="background:{bg}">'
            f'<td class="name">{r["کارشناس"]}</td>'
            f'<td>{_MEDALS.get(rank, "")} {fa(rank)}</td>'
            f'<td><b>{_int(r["paid_coe"])}</b></td>'
            f'<td>{_mil(r["cartable_paid"])}</td>'
            f'<td><span class="ok">✔ عبور</span></td>'
            f'<td>{_pct(r["increase_pct"])}</td>'
            f'<td>{_pct(BASE_COMMISSION_PCT)}</td>'
            f'<td class="pct">{_pct(r["final_commission_pct"])}</td>'
            f'<td>{_int(r["extra_toman"])}</td>'
            f'<td>{fa(_next_tier_text(rank))}</td>'
            f'<td>{change_html}</td></tr>')
    return "".join(rows) or f'<tr><td colspan="11">هنوز کارشناسی از کف {fa(MIN_CARTABLE_MILLION)} میلیون تومان عبور نکرده است.</td></tr>'


def _html(report, prev):
    table = report["table"]
    n_all = len(table)
    n_q = report["n_qualified"]
    in_reward = min(n_q, REWARDED_COUNT)
    ranked = _ranked(table)
    rewarded = ranked[ranked["rank"] <= REWARDED_COUNT]
    cards = [
        ("کارشناسان فعال", fa(n_all), "نفر"),
        (f"عبور از کف {fa(MIN_CARTABLE_MILLION)} میلیون", fa(n_q), "نفر"),
        ("مشمول افزایش پورسانت", fa(in_reward), f"نفر (از {fa(REWARDED_COUNT)})"),
        ("ضریب وصولی نفر اول", _int(ranked["paid_coe"].iat[0]) if n_q else "-", ""),
        ("مجموع درآمد اضافه برآوردی", _mil(rewarded["extra_toman"].sum() / 1_000_000), "میلیون تومان"),
    ]
    cards_html = "".join(
        f'<div class="card"><div class="k">{k}</div><div class="v">{v}</div><div class="u">{u}</div></div>'
        for k, v, u in cards)

    css = _CSS.format(
        reg=_b64(os.path.join(_FONTS, "W_yekan.ttf")),
        bold=_b64(os.path.join(_FONTS, "W_yekan Bold.ttf")),
        rng=_DIGIT_RANGE, accent=_ACCENT, accent_dark=_ACCENT_DARK, band_bg=_BAND_BG,
    )
    return f"""<!DOCTYPE html><html dir="rtl" lang="fa"><head><meta charset="utf-8"><style>{css}</style></head>
<body><div class="wrap">
  <div class="band">
    <div class="top"><div class="logo"><img src="data:image/png;base64,{_b64(_LOGO_PATH)}"></div>
      <div class="title">گزارش جامع {PLAN_NAME} 🏆</div></div>
    <div class="sub">کف ورود: {fa(MIN_CARTABLE_MILLION)} میلیون تومان وصولی کارتابلی - رتبه‌بندی بر اساس ضریب وصولی - {fa(REWARDED_COUNT)} کارشناس برتر مشمول افزایش پورسانت</div>
    <div class="pills"><div class="pill">📅 بازه رقابت: <b>{WINDOW_TEXT}</b></div>
      <div class="pill">{_cutoff_html(report)}</div></div>
  </div>
  <div class="cards">{cards_html}</div>
  <h3>📋 شرح طرح</h3>
  <div class="rules">
    • شرط ورود به جدول پاداش: حداقل <b>{fa(MIN_CARTABLE_MILLION)} میلیون تومان وصولی کارتابلی</b> در بازه رقابت.<br>
    • پس از عبور از کف، رتبه بر اساس <b>ضریب وصولی کارتابلی</b> تعیین می‌شود؛ ضریب وصولی بالاتر = رتبه بهتر = پورسانت بیشتر.<br>
    • <b>پورسانت پایه {_pct(BASE_COMMISSION_PCT)}</b> است و <b>{fa(REWARDED_COUNT)} کارشناس برتر واجد شرایط</b> طبق جدول پله‌ها افزایش پورسانت می‌گیرند.<br>
    • در صورت برابری ضریب وصولی، <b>وصولی کارتابلی</b> بیشتر رتبه بهتر می‌گیرد (رتبه تکراری نداریم).<br>
    • درآمد اضافه برآوردی = وصولی کارتابلی × (پورسانت با پاداش − پورسانت پایه).
  </div>
  <h3>🎯 پله‌های افزایش پورسانت و وضعیت فعلی</h3>
  <table><thead><tr><th>رتبه</th><th>افزایش پورسانت</th><th>پورسانت نهایی</th><th>تعداد فعلی</th>
    <th>کمترین ضریب وصولی در این پله</th></tr></thead>
  <tbody>{_tier_rows_html(table)}</tbody></table>
  <h3>🏅 جدول {fa(REWARDED_COUNT)} کارشناس مشمول پاداش</h3>
  <table><thead><tr><th>نام کارشناس</th><th>رتبه</th><th>ضریب</th><th>وصولی کارتابلی<br>(میلیون تومان)</th>
    <th>وضعیت عبور از کف</th><th>درصد پاداش</th><th>پورسانت عادی</th><th>پورسانت با پاداش</th>
    <th>درآمد اضافه<br>(تومان)</th><th>فاصله تا پله بعدی</th><th>تغییر رتبه</th></tr></thead>
  <tbody>{_top_rows_html(table, prev)}</tbody></table>
  <div class="note">تغییر رتبه نسبت به گزارش قبلی است. لیست کامل همه‌ی {fa(n_all)} کارشناس (شامل افراد زیر کف) در فایل اکسل پیوست آمده است.</div>
  <div class="disc">⚠️ {DISCLAIMER}</div>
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

def _build_xlsx(report, prev, xlsx_path):
    table = report["table"]
    wb = Workbook()
    ws = wb.active
    ws.title = "گزارش کامل"
    ws.sheet_view.rightToLeft = True

    accent = PatternFill("solid", fgColor=_ACCENT_DARK.lstrip("#"))
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin = Side(style="thin", color="E3EAF6")
    border = Border(top=thin, bottom=thin, left=thin, right=thin)

    # سوپروایزر: Excel only, right after the name
    headers = ["نام کارشناس", "سوپروایزر", "رتبه", "ضریب", "وصولی کارتابلی (تومان)", "وضعیت عبور از کف",
               "درصد پاداش (افزایش پورسانت %)", "پورسانت عادی (%)", "پورسانت با پاداش (%)",
               "درآمد اضافه (تومان)", "فاصله تا پله بعدی", "تغییر رتبه"]
    n_cols = len(headers)
    cutoff = "نتیجه نهایی رقابت" if report["is_final"] else f"داده‌ها تا: {_when(report['period_end'])}"
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n_cols)
    ws.cell(row=1, column=1, value=_FILE_BASENAME).font = Font(bold=True, size=14, color=_ACCENT_DARK.lstrip("#"))
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n_cols)
    ws.cell(row=2, column=1, value=(f"بازه رقابت: {WINDOW_TEXT}  |  {cutoff}  |  {len(table)} کارشناس، "
                                     f"{report['n_qualified']} نفر عبور از کف"))
    ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=n_cols)
    ws.cell(row=3, column=1, value=DISCLAIMER).font = Font(bold=True, color="6B5200")
    for r in (1, 2, 3):
        ws.cell(row=r, column=1).alignment = center

    header_row = 5
    for col, h in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=col, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = accent
        c.alignment = center
        c.border = border

    for i, (_, r) in enumerate(table.iterrows(), start=header_row + 1):
        rank = int(r["rank"]) if has_rank(r["rank"]) else None
        change_text, _ = _change(prev, r["کارشناس"], rank)
        if rank is None:
            floor = f"زیر کف - {int(r['floor_gap_toman']):,} تومان تا ورود"
        else:
            floor = "عبور کرده"
        values = [r["کارشناس"], r.get("supervisor", "") or "", rank if rank is not None else "-",
                  round(float(r["paid_coe"]), 2), int(round(float(r["cartable_paid"]) * 1_000_000)), floor,
                  float(r["increase_pct"]), BASE_COMMISSION_PCT, float(r["final_commission_pct"]),
                  int(r["extra_toman"]), _next_tier_text(rank), change_text]
        tier = tier_index(rank)
        fill = PatternFill("solid", fgColor=_TIER_TINTS[tier].lstrip("#")) if tier is not None else None
        for col, val in enumerate(values, start=1):
            c = ws.cell(row=i, column=col, value=val)
            c.alignment = center
            c.border = border
            if fill:
                c.fill = fill
        for col in (1, 2):
            ws.cell(row=i, column=col).alignment = Alignment(horizontal="right", vertical="center")
        for col in (5, 10):
            ws.cell(row=i, column=col).number_format = "#,##0"

    widths = [30, 26, 8, 12, 22, 34, 20, 14, 16, 20, 26, 12]
    for col, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col)].width = w
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(n_cols)}{header_row + len(table)}"

    tiers = wb.create_sheet("پله‌ها")
    tiers.sheet_view.rightToLeft = True
    ranked = _ranked(table)
    for col, h in enumerate(["از رتبه", "تا رتبه", "افزایش پورسانت (%)", "پورسانت نهایی (%)", "تعداد فعلی"], start=1):
        c = tiers.cell(row=1, column=col, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = accent
        c.alignment = center
    for i, (first, last, inc) in enumerate(_tier_ranges(), start=2):
        count = int(((ranked["rank"] >= first) & (ranked["rank"] <= last)).sum())
        for col, val in enumerate([first, last, inc, final_commission_pct(inc), count], start=1):
            tiers.cell(row=i, column=col, value=val).alignment = center
    for col in range(1, 6):
        tiers.column_dimensions[get_column_letter(col)].width = 18

    wb.save(xlsx_path)
    return xlsx_path


def _caption(report):
    if report["is_final"]:
        head = f"{_FILE_BASENAME} - نتیجه نهایی ({WINDOW_TEXT})"
    else:
        head = f"{_FILE_BASENAME} - وضعیت تا {_when(report['period_end'])}"
    return f"{head}\n\n{DISCLAIMER}"


def build_report_files(report, prev):
    out_dir = os.path.join(_builder._OUTPUT_DIR, "report", report["slot_jdt"].strftime("%Y_%m_%d_%H%M"))
    os.makedirs(out_dir, exist_ok=True)
    pdf_path = _build_pdf(report, prev, os.path.join(out_dir, f"{_FILE_BASENAME}.pdf"))
    xlsx_path = _build_xlsx(report, prev, os.path.join(out_dir, f"{_FILE_BASENAME}.xlsx"))
    return pdf_path, xlsx_path


def render(report, reward_id, slot):
    prev = _previous_ranks(report["slot_jdt"])
    pdf_path, xlsx_path = build_report_files(report, prev)
    caption = _caption(report)
    messages = []
    for name in RECIPIENTS:
        for path in (pdf_path, xlsx_path):
            messages.append(OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=name,
                                            chat_user_id="", contact=name, text=caption, image=path,
                                            report_destination=True))
    return messages
