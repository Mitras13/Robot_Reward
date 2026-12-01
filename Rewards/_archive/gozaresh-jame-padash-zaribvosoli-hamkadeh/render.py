"""
gozaresh-jame-padash-zaribvosoli-hamkadeh/render.py

One-off final report (user 2026-10-18 - see requirements.py for why). A
real multi-page PDF via Playwright's native page.pdf() print, NOT a single
full-page PNG screenshot wrapped in a PDF - the same lesson learned on
gozaresh-jame-padash-zaribvosoli-5040 the same day: a screenshot of a
several-hundred-row table is taller than Chromium's ~16384px internal
tile-texture limit and gets corrupted (header spliced into the middle of
the table, rows missing). page.pdf() paginates natively, with the table's
<thead> repeating on every page for free.

Every کارشناس with a ضریب وصولی > 0 is listed (477 people, user explicitly
asked for the complete list, not a top-N) - the source builder already
drops anyone with paid_coe == 0.

همکده red palette (#cf2547 / #a31a37 / #fdeef1 / #fff6f7), reused as-is
from gozaresh-jame-rotbebandi-hamkadeh - same company, same established
look. Footer: «واحد سازنده گزارش: واحد آنالیز گزارشات».

Recipients (2026-09-30 user decision, reused from gozaresh-jame-rotbebandi-
hamkadeh/padash-vosol-bastei-karshenasan-hamkadeh-19mehr - the standing
4-group list for every hamkadeh کارشناس-level comprehensive report):
    - کانال گزارشات روتین
    - 2کانال گزارشات سرپرستان همکده
    - 2 کانال گزارشات سوپروایزران همکده
    - کارشناسان فروش همکده
"""

import base64
import os

from playwright.sync_api import sync_playwright

from Senders.message import OutboundMessage

RECIPIENTS = [
    "کانال گزارشات روتین",
    "2کانال گزارشات سرپرستان همکده",
    "2 کانال گزارشات سوپروایزران همکده",
    "کارشناسان فروش همکده",
]

_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs")
_LOGO_PATH = os.path.join(_HERE, "assets", "logo_icon.png")
_FONTS = r"C:\Windows\Fonts"
_DIGIT_RANGE = "U+0030-0039,U+06F0-06F9,U+0660-0669,U+066A-066C,U+0025,U+002B-002E,U+003A,U+2212"

_FILE_BASENAME = "گزارش جامع رقابت ضریب وصولی کارشناسان همکده"

_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
MONTH_NAMES = [
    "", "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]

_ACCENT = "#cf2547"
_ACCENT_DARK = "#a31a37"
_BAND_BG = "#fdeef1"
_STRIPE_BG = "#fff6f7"
_MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


def fa(x):
    return str(x).translate(_FA)


def num(x):
    return fa(f"{int(round(x)):,}")


def _b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def _when(jdt):
    return f"{fa(jdt.day)} {MONTH_NAMES[jdt.month]} ساعت ۲۴:۰۰"


_CSS = """
@font-face {{ font-family: 'Y'; src: url(data:font/ttf;base64,{reg}) format('truetype'); font-weight: normal; }}
@font-face {{ font-family: 'Y'; src: url(data:font/ttf;base64,{bold}) format('truetype'); font-weight: bold; }}
@font-face {{ font-family: 'Y'; src: local('Tahoma'); unicode-range: {rng}; font-weight: normal; }}
@font-face {{ font-family: 'Y'; src: local('Tahoma Bold'); unicode-range: {rng}; font-weight: bold; }}
body {{ margin: 0; font-family: 'Y', Tahoma, sans-serif; background: #ffffff; color: #232323; }}
.wrap {{ width: 1040px; background: #ffffff; padding-bottom: 20px; }}
.band {{ background: linear-gradient(135deg, {accent} 0%, {accent_dark} 100%); padding: 26px 40px 28px; text-align: center; }}
.top {{ display: flex; align-items: center; justify-content: center; gap: 14px; }}
.logo {{ background: #fff; border-radius: 16px; padding: 8px 16px; display: flex; align-items: center; box-shadow: 0 2px 8px rgba(0,0,0,.2); }}
.logo img {{ height: 38px; display: block; }}
.title {{ color: #fff; font-size: 28px; font-weight: bold; }}
.sub {{ color: #ffe3ea; font-size: 18px; margin-top: 8px; font-weight: bold; }}
.pills {{ display: flex; justify-content: center; gap: 12px; margin-top: 16px; flex-wrap: wrap; }}
.pill {{ background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.45); border-radius: 30px; padding: 9px 22px; color: #fff; font-size: 15px; }}
.cards {{ display: flex; gap: 14px; margin: 20px 30px 0; }}
.card {{ flex: 1; border: 1px solid #f6c9d2; background: {band_bg}; border-radius: 14px; padding: 14px 10px; text-align: center; }}
.card .k {{ font-size: 13px; color: {accent_dark}; }}
.card .v {{ font-size: 23px; font-weight: bold; color: {accent_dark}; margin-top: 6px; }}
.card .u {{ font-size: 12px; color: #a66672; }}
.sec {{ margin: 22px 30px 0; font-size: 17px; font-weight: bold; color: {accent_dark}; }}
table {{ width: calc(100% - 60px); margin: 10px 30px 0; border-collapse: collapse; }}
thead th {{ background: {accent_dark}; color: #fff; font-size: 14px; padding: 11px 6px; }}
tbody td {{ font-size: 14px; padding: 8px 6px; text-align: center; border-bottom: 1px solid #f3e3e6; }}
tbody tr:nth-child(even) {{ background: {stripe_bg}; }}
td.name {{ text-align: right; padding-right: 12px; font-weight: bold; }}
td.prize {{ font-weight: bold; color: {accent_dark}; }}
.foot {{ margin: 20px 30px 0; padding-top: 12px; border-top: 2px solid {accent}; text-align: center; font-size: 14px; color: {accent_dark}; }}
"""


def _rows_html(table):
    rows = []
    for _, r in table.iterrows():
        rank = int(r["rank"])
        rows.append(
            f'<tr>'
            f'<td>{_MEDALS.get(rank, "")} {fa(rank)}</td>'
            f'<td class="name">{r["کارشناس"]}</td>'
            f'<td><b>{num(r["paid_coe"])}</b></td>'
            f'<td>{num(r["paid"])}</td>'
            f'<td>{num(r["cartable_paid"])}</td>'
            f'<td class="prize">{fa(r["final_commission_pct"])}٪</td></tr>')
    return "".join(rows)


def _html(report):
    table = report["table"]

    period_start = report["period_start"]
    period_end = report["period_end"]
    window = f"📅 بازه رقابت: <b>{fa(period_start.day)} الی {fa(period_end.day)} {MONTH_NAMES[period_start.month]} ساعت ۲۴:۰۰</b>"

    cards = [
        ("کارشناسان دارای ضریب وصولی", num(len(table)), "نفر"),
        ("مجموع وصولی کل", num(table["paid"].sum()), "تومان"),
        ("مجموع وصولی کارتابلی", num(table["cartable_paid"].sum()), "تومان"),
        ("میانگین ضریب وصولی", num(table["paid_coe"].mean() if len(table) else 0), ""),
    ]
    cards_html = "".join(
        f'<div class="card"><div class="k">{k}</div><div class="v">{v}</div><div class="u">{u}</div></div>'
        for k, v, u in cards)

    css = _CSS.format(
        reg=_b64(os.path.join(_FONTS, "W_yekan.ttf")),
        bold=_b64(os.path.join(_FONTS, "W_yekan Bold.ttf")),
        rng=_DIGIT_RANGE,
        accent=_ACCENT, accent_dark=_ACCENT_DARK,
        band_bg=_BAND_BG, stripe_bg=_STRIPE_BG,
    )
    return f"""<!DOCTYPE html><html dir="rtl" lang="fa"><head><meta charset="utf-8"><style>{css}</style></head>
<body><div class="wrap">
  <div class="band">
    <div class="top"><div class="logo"><img src="data:image/png;base64,{_b64(_LOGO_PATH)}"></div>
      <div class="title">گزارش جامع رقابت ضریب وصولی کارشناسان همکده 🏆</div></div>
    <div class="sub">نتیجه نهایی رقابت</div>
    <div class="pills"><div class="pill">{window}</div><div class="pill">📌 <b>نتیجه نهایی رقابت</b></div></div>
  </div>
  <div class="cards">{cards_html}</div>
  <div class="sec">{fa(len(table))} کارشناس دارای ضریب وصولی</div>
  <table><thead><tr><th>رتبه</th><th>کارشناس</th><th>ضریب وصولی</th>
    <th>وصولی کل (تومان)</th><th>وصولی کارتابلی (تومان)</th><th>درصد پورسانت نهایی</th></tr></thead>
  <tbody>{_rows_html(table)}</tbody></table>
  <div class="foot">واحد سازنده گزارش: <b>واحد آنالیز گزارشات</b></div>
</div></body></html>"""


def render(report, reward_id, slot):
    out_dir = os.path.join(_OUTPUT_DIR, report["slot_jdt"].strftime("%Y_%m_%d_%H%M"))
    os.makedirs(out_dir, exist_ok=True)
    html_path = os.path.join(out_dir, f"{_FILE_BASENAME}.html")
    pdf_path = os.path.join(out_dir, f"{_FILE_BASENAME}.pdf")

    html = _html(report)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.set_content(html)
        page.pdf(path=pdf_path, width="1100px", height="1550px", print_background=True,
                 margin={"top": "24px", "right": "24px", "bottom": "24px", "left": "24px"})
        browser.close()

    period_start = report["period_start"]
    period_end = report["period_end"]
    caption = f"{_FILE_BASENAME} - نتیجه نهایی ({fa(period_start.day)} تا {fa(period_end.day)} مهر)"
    return [
        OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=name,
                        chat_user_id="", contact=name, text=caption, image=pdf_path)
        for name in RECIPIENTS
    ]
