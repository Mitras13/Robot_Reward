"""
ersal-mojadad-gozareshat-nahaei-mehr-3nafar/render.py

Six separate final reports (user 2026-10-25), each as a PDF + an xlsx whose
file names carry the reward's full name and exact window, sent only to the
three RECIPIENTS below.

  1. رقابت افزایش ضریب وصولی کارشناسان 5040          - PDF = the live
     gozaresh-jame-padash-zaribvosoli-5040 page (top 200), xlsx = ALL rows
  2. طرح رقابت ویژه ضریب وصولی کارشناسان همکده        - PDF = the live
     gozaresh-jame-padash-zaribvosoli-hamkadeh page, xlsx = all rows
  3. گزارش جامع پاداش‌های همکده (سرپرست‌ها و سوپروایزرها) - PDF = the live
     gozaresh-jame-padash-hamkadeh-mehr page, xlsx = one sheet per reward
  4-6. سوپروایزر گروه اول / سوپروایزر گروه دوم / سرپرستان - one page each,
     same همکده design and table sections as report 3, own xlsx

The live pages are reused through their own _html() functions (read-only
imports, nothing in those folders is written). The live comprehensive همکده
page still says the supervisor ضریب tolerance is «۶ درصد» while the builders
use COE_TOLERANCE_PCT = 15 (changed 2026-10-18) - fixed here in reports 3-5
only, from the builder's own constant; the live reward is untouched.
"""

import base64
import importlib
import os

import img2pdf
import jdatetime
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from playwright.sync_api import sync_playwright

from Senders.message import OutboundMessage

# (contact, messenger username) - username sends directly (no name search,
# no wrong-person match). لیلا اکبرلو's username was learned from the 09:30
# send's name-search result (1405/08/03).
RECIPIENTS = [
    ("پگاه خزائی", "p.khazaii"),
    ("لیلا اکبرلو", "l.akbarloo"),
    ("میترا سرخوش", "msarkhosh"),
]

_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs")
_REWARDS_DIR = os.path.dirname(_HERE)
_HK_LOGO = os.path.join(_REWARDS_DIR, "gozaresh-jame-padash-hamkadeh-mehr", "assets", "logo_icon.png")
_FONTS = r"C:\Windows\Fonts"
_DIGIT_RANGE = "U+0030-0039,U+06F0-06F9,U+0660-0669,U+066A-066C,U+0025,U+002B-002E,U+003A,U+2212"

_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
MONTH_NAMES = [
    "", "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]

_RED, _RED_LIGHT = "A31A37", "CF2547"
_BLUE, _BLUE_LIGHT = "1C4FBF", "2F6FED"


def _mod(reward_id, name):
    return importlib.import_module(f"Rewards.{reward_id}.{name}")


def fa(x):
    return str(x).translate(_FA)


def _short_window(start, end):
    return fa(f"{start.day} تا {end.day} {MONTH_NAMES[end.month]} {end.year}")


def _exact_window(start, end):
    return fa(f"از {start.day} {MONTH_NAMES[start.month]} {start.year} ساعت 00:00 "
              f"تا {end.day} {MONTH_NAMES[end.month]} {end.year} ساعت 24:00")


def _b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


# ---------------------------------------------------------------- outputs

def _print_pdf(html, pdf_path, width, height):
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.set_content(html)
        page.pdf(path=pdf_path, width=width, height=height, print_background=True,
                 margin={"top": "24px", "right": "24px", "bottom": "24px", "left": "24px"})
        browser.close()


def _screenshot_pdf(html, pdf_path):
    png_path = pdf_path[:-4] + ".png"
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(device_scale_factor=2)
        page.set_content(html)
        page.locator(".wrap").screenshot(path=png_path, type="png")
        browser.close()
    with open(pdf_path, "wb") as f:
        f.write(img2pdf.convert(png_path))


def _write_xlsx(path, title, subtitle, sheets, color, color_light):
    """sheets: [(sheet_name, headers, rows)] - title + window rows on top,
    bold colored header, frozen header, RTL, width from the longest value."""
    wb = Workbook()
    wb.remove(wb.active)
    center = Alignment(horizontal="center", vertical="center")
    for sheet_name, headers, rows in sheets:
        ws = wb.create_sheet(sheet_name[:31])
        ws.sheet_view.rightToLeft = True
        n = len(headers)
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n)
        c = ws.cell(row=1, column=1, value=title)
        c.font = Font(name="Tahoma", size=14, bold=True, color="FFFFFF")
        c.fill = PatternFill(fill_type="solid", fgColor=color)
        c.alignment = center
        ws.row_dimensions[1].height = 26
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n)
        c = ws.cell(row=2, column=1, value=subtitle)
        c.font = Font(name="Tahoma", size=11, color=color)
        c.alignment = center
        for col, name in enumerate(headers, start=1):
            c = ws.cell(row=4, column=col, value=name)
            c.font = Font(name="Tahoma", size=11, bold=True, color="FFFFFF")
            c.fill = PatternFill(fill_type="solid", fgColor=color_light)
            c.alignment = center
        for i, row in enumerate(rows, start=5):
            for col, val in enumerate(row, start=1):
                ws.cell(row=i, column=col, value=val).alignment = center
        ws.freeze_panes = ws.cell(row=5, column=1)
        for col in range(1, n + 1):
            longest = max([len(str(headers[col - 1]))] + [len(str(r[col - 1])) for r in rows])
            ws.column_dimensions[get_column_letter(col)].width = min(max(10, longest + 4), 45)
    wb.save(path)


# ---------------------------------------------------- همکده single-reward page

_HK_CSS = """
@font-face{{font-family:Y;src:url(data:font/ttf;base64,{yekan})}}
@font-face{{font-family:Y;font-weight:bold;src:url(data:font/ttf;base64,{yekan_bold})}}
@font-face{{font-family:Y;src:url(data:font/ttf;base64,{tahoma});unicode-range:{rng}}}
@font-face{{font-family:Y;font-weight:bold;src:url(data:font/ttf;base64,{tahoma_bold});unicode-range:{rng}}}
body{{margin:0;font-family:Y,sans-serif;background:#fff;color:#222}}
.wrap{{width:1120px;padding-bottom:24px}}
.band{{background:linear-gradient(135deg,#cf2547,#a31a37);color:#fff;text-align:center;padding:26px 30px}}
.band h1{{margin:0;font-size:28px}}
.br{{display:flex;align-items:center;justify-content:center;gap:14px}}
.logo{{background:#fff;border-radius:16px;padding:8px 16px;box-shadow:0 2px 8px rgba(0,0,0,.18)}}
.logo img{{height:38px;display:block}}
.band .p{{margin-top:12px;display:inline-block;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.4);border-radius:30px;padding:7px 22px;font-size:16px}}
.sec{{padding:0 30px}}
h2{{color:#a31a37;font-size:21px;margin:26px 0 6px;border-bottom:2px solid #cf2547;padding-bottom:6px}}
.note{{font-size:13.5px;color:#555;margin:6px 0 10px;line-height:1.9}}
table{{width:100%;border-collapse:collapse;font-size:14.5px}}
th{{background:#fdeef1;color:#a31a37;padding:9px 6px;border-bottom:2px solid #cf2547}}
td{{padding:7px 6px;text-align:center;border-bottom:1px solid #eee}}
td.n{{text-align:right}}
tr.win td{{background:#eef6f0}} tr.out td{{color:#999;background:#fafafa}}
.up{{color:#2e7d4f;font-weight:bold}} .down{{color:#c62828;font-weight:bold}}
.cards{{display:flex;gap:12px;padding:20px 30px 0}}
.card{{flex:1;border:1px solid #f1c7d0;border-radius:12px;padding:12px;text-align:center;background:#fff6f7}}
.card .t{{font-weight:bold;color:#a31a37}} .card .v{{font-size:24px;font-weight:bold;margin:6px 0}} .card .s{{font-size:12px;color:#666}}
.foot{{margin:28px 30px 0;padding-top:12px;border-top:2px solid #cf2547;text-align:center;font-size:15px;color:#a31a37}}
"""


def _hk_page(title, window_text, cards, section_html):
    css = _HK_CSS.format(
        yekan=_b64(os.path.join(_FONTS, "W_yekan.ttf")), yekan_bold=_b64(os.path.join(_FONTS, "W_yekan Bold.ttf")),
        tahoma=_b64(os.path.join(_FONTS, "tahoma.ttf")), tahoma_bold=_b64(os.path.join(_FONTS, "tahomabd.ttf")),
        rng=_DIGIT_RANGE,
    )
    cards_html = "<div class='cards'>" + "".join(
        f"<div class='card'><div class='t'>{t}</div><div class='v'>{v}</div><div class='s'>{s}</div></div>"
        for t, v, s in cards) + "</div>"
    return f"""<!DOCTYPE html><html dir='rtl' lang='fa'><head><meta charset='utf-8'><style>{css}</style></head>
<body><div class='wrap'>
<div class='band'><div class='br'><div class='logo'><img src='data:image/png;base64,{_b64(_HK_LOGO)}'></div>
<h1>{title} 🏆</h1></div><div class='p'>📅 {window_text} - 📌 نتیجه نهایی</div></div>
{cards_html}
<div class='sec'>{section_html}</div>
<div class='foot'>واحد سازنده گزارش: <b>واحد آنالیز گزارشات</b></div>
</div></body></html>"""


def _supervisor_section(rj, rep, b):
    """Same table as the live comprehensive page, note with the real tolerance."""
    html = rj._supervisor_section(rep, b, "")
    return html.replace("حداکثر ۶ درصد", f"حداکثر {fa(b.COE_TOLERANCE_PCT)} درصد").replace("<h2>🏅 </h2>", "")


def _supervisor_rows(rep):
    rows = []
    for _, r in rep["teams"].iterrows():
        ok = bool(r["eligible"])
        rows.append((
            int(r["rank"]) if ok else "حذف (افت ضریب)", " ".join(str(r["supervisor"]).split()),
            int(r["base_count"]), int(r["paid_toman"]), int(r["avg_toman"]),
            round(float(r["team_coe"]), 1), round(float(r["coe_vs_overall_pct"]), 1),
            "بله" if ok else "خیر", int(r["prize_million"]),
        ))
    return rows


_SUPERVISOR_HEADERS = [
    "رتبه", "سوپروایزر", "کارشناس مبنا", "وصولی کل (تومان)", "میانگین هر کارشناس (تومان)",
    "ضریب وصولی تیم", "اختلاف با ضریب کل (٪)", "واجد شرایط", "پاداش (میلیون تومان)",
]


def _sarparast_rows(s, contacts):
    rows = []
    for _, r in s["teams"].iterrows():
        rows.append((
            int(r["rank"]), " ".join(str(r["sarparast"]).replace("*", " ").split()),
            contacts.get(r["sarparast"], "").split("(")[0].strip(),
            round(float(r["expected_million"]), 1), round(float(r["actual_million"]), 1),
            round(float(r["growth_pct"]), 1), int(r["prize_million"]),
        ))
    return rows


_SARPARAST_HEADERS = [
    "رتبه", "تیم", "سرپرست", "وصولی بازه قبل (میلیون تومان)", "وصولی جاری (میلیون تومان)",
    "رشد (٪)", "پاداش (میلیون تومان)",
]


# ------------------------------------------------------------------ reports

# user 2026-10-25: commission-based rewards also show the reward itself - the
# part above the base commission every کارشناس earns anyway - as % and تومان.
_COMMISSION_HEADERS = [
    "درصد پورسانت پایه", "درصد پورسانت نهایی", "درصد افزایش نسبت به پورسانت پایه",
    "درصد مازاد بر پورسانت", "مبلغ کل پورسانت (تومان)", "مبلغ مازاد بر پورسانت - پاداش خالص (تومان)",
]


def _commission_cells(paid_toman, base_pct, final_pct):
    """(base %, final %, increase %, مازاد %, total تومان, مازاد تومان) -
    مازاد = وصولی کل × (درصد نهایی − درصد پایه), same formula as the 5040
    builder's «پاداش مازاد بر آوردی»."""
    return (
        round(base_pct, 2), round(final_pct, 2),
        round((final_pct / base_pct - 1) * 100, 2) if base_pct else 0.0,
        round(final_pct - base_pct, 2),
        int(round(paid_toman * final_pct / 100)),
        int(round(paid_toman * (final_pct - base_pct) / 100)),
    )


def _report_zarib_5040(rep, out_dir, updated, with_pdf=True):
    r5040 = _mod("gozaresh-jame-padash-zaribvosoli-5040", "render")
    src = _mod("padash-zaribvosoli-5040-18-30mehr", "requirements")
    title = "رقابت افزایش ضریب وصولی کارشناسان 5040"
    base = os.path.join(out_dir, f"گزارش نهایی {title} - {_short_window(src.CAMPAIGN_START, src.CAMPAIGN_END)}")
    if with_pdf:
        _print_pdf(r5040._html(rep), base + ".pdf", "1160px", "1600px")

    table = rep["table"].sort_values("رتبه", kind="mergesort")
    base_pct = rep["base_percent"] * 100
    rows = [(
        int(r["رتبه"]), r["نام کارشناس"], r["supervisor"], round(r["ضریب وصول"], 2),
        int(round(r["cartable_toman"])), int(round(r["paid_toman"])),
        *_commission_cells(r["paid_toman"], base_pct, r["درصد نهایی پورسانت"] * 100),
    ) for _, r in table.iterrows()]
    headers = ["رتبه", "کارشناس", "سوپروایزر", "ضریب وصولی", "وصولی کارتابلی (تومان)", "وصولی کل (تومان)",
               *_COMMISSION_HEADERS]
    window = _exact_window(src.CAMPAIGN_START, src.CAMPAIGN_END)
    _write_xlsx(base + ".xlsx", f"گزارش نهایی {title}", f"بازه: {window}   |   نتیجه نهایی - {updated}",
                [("همه کارشناسان", headers, rows)], _BLUE, _BLUE_LIGHT)
    return title, window, base


def _report_zarib_hamkadeh(rep, out_dir, updated, with_pdf=True):
    rh = _mod("gozaresh-jame-padash-zaribvosoli-hamkadeh", "render")
    title = "طرح رقابت ویژه ضریب وصولی کارشناسان همکده"
    start, end = rep["period_start"], rep["period_end"]
    base = os.path.join(out_dir, f"گزارش نهایی {title} - {_short_window(start, end)}")
    if with_pdf:
        _print_pdf(rh._html(rep), base + ".pdf", "1100px", "1550px")

    # SP.HK.SPK money columns are میلیون تومان -> تومان here.
    rows = [(
        int(r["rank"]), r["کارشناس"], int(round(r["paid_coe"])),
        int(round(r["paid"] * 1_000_000)), int(round(r["cartable_paid"] * 1_000_000)),
        *_commission_cells(r["paid"] * 1_000_000, rep["base_commission_pct"], r["final_commission_pct"]),
    ) for _, r in rep["table"].iterrows()]
    headers = ["رتبه", "کارشناس", "ضریب وصولی", "وصولی کل (تومان)", "وصولی کارتابلی (تومان)",
               *_COMMISSION_HEADERS]
    window = _exact_window(start, end)
    _write_xlsx(base + ".xlsx", f"گزارش نهایی {title}", f"بازه: {window}   |   نتیجه نهایی - {updated}",
                [("همه کارشناسان", headers, rows)], _RED, _RED_LIGHT)
    return title, window, base


def _hamkadeh_reports(jame, out_dir, updated, with_pdf=True):
    rj = _mod("gozaresh-jame-padash-hamkadeh-mehr", "render")
    req = _mod("gozaresh-jame-padash-hamkadeh-mehr", "requirements")
    contacts = _mod("padash-sarparast-hamkadeh-11-30mehr", "render").CONTACTS
    g1, g2, s = jame["group1"], jame["group2"], jame["sarparast"]
    g1b, g2b = jame["modules"]["group1"], jame["modules"]["group2"]
    short = _short_window(req.CAMPAIGN_START, req.CAMPAIGN_END)
    window = _exact_window(req.CAMPAIGN_START, req.CAMPAIGN_END)
    subtitle = f"بازه: {window}   |   نتیجه نهایی - {updated}"
    done = []

    # 3. comprehensive (live page, tolerance text corrected)
    title = "جامع پاداش‌های همکده - سرپرست‌ها و سوپروایزرها"
    base = os.path.join(out_dir, f"گزارش نهایی {title} - {short}")
    html, _ = rj._html(jame, contacts)
    html = html.replace("حداکثر ۶ درصد", f"حداکثر {fa(g1b.COE_TOLERANCE_PCT)} درصد")
    if with_pdf:
        _screenshot_pdf(html, base + ".pdf")
    _write_xlsx(base + ".xlsx", f"گزارش نهایی {title}", subtitle, [
        ("سرپرستان", _SARPARAST_HEADERS, _sarparast_rows(s, contacts)),
        ("سوپروایزر گروه اول", _SUPERVISOR_HEADERS, _supervisor_rows(g1)),
        ("سوپروایزر گروه دوم", _SUPERVISOR_HEADERS, _supervisor_rows(g2)),
    ], _RED, _RED_LIGHT)
    done.append((title, window, base))

    # 4-5. each supervisor group on its own
    for rep, b, title in (
        (g1, g1b, "پاداش ویژه سوپروایزرهای فروش همکده - گروه اول"),
        (g2, g2b, "پاداش ویژه سوپروایزرهای فروش همکده - گروه دوم"),
    ):
        teams = rep["teams"]
        cards = [
            ("پاداش تخصیص‌یافته", f"{fa(int(teams['prize_million'].sum()))} از {fa(sum(b.PRIZES_MILLION_TOMAN))}", "میلیون تومان"),
            ("تیم‌های واجد شرایط", f"{fa(int(teams['eligible'].sum()))} از {fa(len(teams))}", b.GROUP_DESC),
            ("ضریب وصولی کل همکده", rj.num(rep["overall_coe"], 1), f"حد مجاز {rj.num(rep['min_coe'], 1)}"),
        ]
        base = os.path.join(out_dir, f"گزارش نهایی {title} - {short}")
        if with_pdf:
            _screenshot_pdf(_hk_page(title, window, cards, _supervisor_section(rj, rep, b)), base + ".pdf")
        _write_xlsx(base + ".xlsx", f"گزارش نهایی {title}", subtitle,
                    [(b.GROUP_LABEL, _SUPERVISOR_HEADERS, _supervisor_rows(rep))], _RED, _RED_LIGHT)
        done.append((title, window, base))

    # 6. سرپرستان on its own
    title = "پاداش ویژه سرپرستان فروش همکده"
    st = s["teams"]
    prev, cur = st["expected_million"].sum(), st["actual_million"].sum()
    growth = (cur - prev) / prev * 100 if prev else 0.0
    cards = [
        ("رشد کل وصولی همکده", rj.pct(growth), f"{rj.num(cur, 1)} در برابر {rj.num(prev, 1)} میلیون تومان"),
        ("پاداش تخصیص‌یافته", f"{fa(int(st['prize_million'].sum()))} از {fa(rj.SARPARAST_BUDGET_MILLION)}", "میلیون تومان"),
        ("تیم‌های سرپرستی", fa(len(st)), "تیم"),
    ]
    section = rj._sarparast_section(s, contacts).replace("<h2>🏆 پاداش ویژه سرپرستان فروش همکده</h2>", "")
    base = os.path.join(out_dir, f"گزارش نهایی {title} - {short}")
    if with_pdf:
        _screenshot_pdf(_hk_page(title, window, cards, section), base + ".pdf")
    _write_xlsx(base + ".xlsx", f"گزارش نهایی {title}", subtitle,
                [("سرپرستان", _SARPARAST_HEADERS, _sarparast_rows(s, contacts))], _RED, _RED_LIGHT)
    done.append((title, window, base))
    return done


def render(report, reward_id, slot, with_pdf=True):
    """with_pdf=False: build and send only the xlsx files (used by
    ersal-mojadad-excel-nahaei-mehr-3nafar)."""
    out_dir = os.path.join(_OUTPUT_DIR, report["slot_jdt"].strftime("%Y_%m_%d_%H%M"))
    os.makedirs(out_dir, exist_ok=True)
    now = report.get("data_jdt") or jdatetime.datetime.now()  # data_jdt: pinned download time
    updated = fa(f"داده‌ها به‌روزرسانی‌شده در {now.day} {MONTH_NAMES[now.month]} {now.year} ساعت {now.strftime('%H:%M')}")

    reports = [
        _report_zarib_5040(report["zarib_5040"], out_dir, updated, with_pdf),
        _report_zarib_hamkadeh(report["zarib_hamkadeh"], out_dir, updated, with_pdf),
        *_hamkadeh_reports(report["jame_hamkadeh"], out_dir, updated, with_pdf),
    ]

    messages = []
    for contact, username in RECIPIENTS:
        for title, window, base in reports:
            caption = f"گزارش نهایی {title}\nبازه دقیق: {window}\n📌 نتیجه نهایی - {updated}"
            for ext in ((".pdf", ".xlsx") if with_pdf else (".xlsx",)):
                messages.append(OutboundMessage(
                    reward_id=reward_id, slot=slot, panel_user_id=contact,
                    chat_user_id=username, contact=contact, text=caption, image=base + ext,
                ))
    return messages
