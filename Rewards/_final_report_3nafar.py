"""
Shared by the ersal-mojadad-excel-*-3nafar one-off rewards.

User 2026-11-07 (1405/08/16): 9 hours (12 hours from 1405/08/19) after a reward ends, its final report is
rebuilt from a fresh download and sent ONLY to پگاه خزائی, لیلا اکبرلو and
میترا سرخوش, always as xlsx. The heading carries the reward's name; subject
and window are their own rows. There is no separate «نام پاداش» row.

Results come from a private copy of the source reward's own builder, so the
formulas stay in one place and the source's outputs/ is never written to.
"""

import importlib
import importlib.util
import os
from copy import copy

import jdatetime
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, GradientFill, PatternFill, Side
from openpyxl.styles.fills import Stop
from openpyxl.utils import get_column_letter

from Rewards._reward_cell_style import is_percent_column, signed_style
from Senders.message import OutboundMessage

RECIPIENTS = [
    ("پگاه خزائی", "p.khazaii"),
    ("لیلا اکبرلو", "l.akbarloo"),
    ("میترا سرخوش", "msarkhosh"),
]

_REWARDS_DIR = os.path.dirname(os.path.abspath(__file__))
_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_MONTHS = ["", "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
           "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]

_DARK, _LIGHT, _SOFT = "2457A7", "4A7BC8", "EFF5FC"
_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
_RIGHT = Alignment(horizontal="right", vertical="center", wrap_text=True)


def fa(value):
    return str(value).translate(_FA)


def _date(jdt):
    return fa(f"{jdt.day} {_MONTHS[jdt.month]} {jdt.year}")


def exact_window(start, end):
    return f"از {_date(start)} ساعت {fa(start.strftime('%H:%M:%S'))} تا {_date(end)} ساعت {fa(end.strftime('%H:%M:%S'))}"


def short_window(start, end):
    if start.month == end.month:
        return fa(f"{start.day} تا {end.day} {_MONTHS[end.month]} {end.year}")
    return fa(f"{start.day} {_MONTHS[start.month]} تا {end.day} {_MONTHS[end.month]} {end.year}")


def get_requirements(source_reward, slot_jdt):
    return importlib.import_module(f"Rewards.{source_reward}.requirements").get_requirements(slot_jdt)


def build(source_reward, own_file, raw_paths, slot_jdt):
    package = f"Rewards.{source_reward}"
    importlib.import_module(package)
    spec = importlib.util.spec_from_file_location(
        f"{package}._final_3nafar_builder", os.path.join(_REWARDS_DIR, source_reward, "builder.py"))
    builder = importlib.util.module_from_spec(spec)
    builder.__package__ = package
    spec.loader.exec_module(builder)
    builder._OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(own_file)), "outputs", "_tables")

    report = builder.build(raw_paths, slot_jdt)
    report["slot_jdt"] = slot_jdt
    report["builder"] = builder
    report["req"] = importlib.import_module(f"{package}.requirements")
    return report


def _write_xlsx(path, title, info, headers, rows, totals, money_cols, *, final=True,
                money_format="#,##0", palette=(_DARK, _LIGHT, _SOFT), footer="",
                table_border_color=None):
    dark, accent, tint = palette
    table_border = None
    if table_border_color:
        line = Side(style="thin", color=table_border_color)
        table_border = Border(left=line, right=line, top=line, bottom=line)
    wb = Workbook()
    ws = wb.active
    ws.title = "گزارش نهایی" if final else "گزارش عملکرد"
    ws.sheet_view.rightToLeft = True
    n = len(headers)

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n)
    c = ws.cell(row=1, column=1, value=f"{ws.title} {title}")
    c.font = Font(name="Tahoma", size=14, bold=True, color="FFFFFF")
    c.fill = PatternFill(fill_type="solid", fgColor=dark)
    c.alignment = _CENTER
    ws.row_dimensions[1].height = 30

    for row, (label, value) in enumerate(info, start=2):
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=n)
        c = ws.cell(row=row, column=1, value=label)
        c.font = Font(name="Tahoma", size=11, bold=True, color=dark)
        c.fill = PatternFill(fill_type="solid", fgColor=tint)
        c.alignment = _RIGHT
        c = ws.cell(row=row, column=3, value=value)
        c.font = Font(name="Tahoma", size=11)
        c.alignment = _RIGHT
        if isinstance(value, int):
            c.number_format = "#,##0"
        # long rule text wraps inside the merged cell
        ws.row_dimensions[row].height = 22 if len(str(value)) < 90 else 44

    header_row = len(info) + 3
    for col, name in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=col, value=name)
        c.font = Font(name="Tahoma", size=11, bold=True, color="FFFFFF")
        c.fill = PatternFill(fill_type="solid", fgColor=accent)
        c.alignment = _CENTER
        if table_border:
            c.border = table_border
    ws.row_dimensions[header_row].height = 34

    for i, values in enumerate([*rows, totals], start=header_row + 1):
        is_total = i == header_row + 1 + len(rows)
        for col, value in enumerate(values, start=1):
            c = ws.cell(row=i, column=col, value=value)
            c.font = Font(name="Tahoma", size=11, bold=is_total)
            c.alignment = _CENTER
            if table_border:
                c.border = table_border
            if is_total:
                c.fill = PatternFill(fill_type="solid", fgColor=tint)
            if col in money_cols:
                c.number_format = ("#,##0" if isinstance(value, (int, float))
                                   and value == int(value) else money_format)
            percent = is_percent_column(headers[col - 1])
            if percent and isinstance(value, (int, float)):
                precision = "0" if value == int(value) else "0.00"
                c.number_format = f'+{precision}"٪";-{precision}"٪";0"٪"'
            style = signed_style(value, percent)
            if style:
                color, bar, fraction = style
                font = copy(c.font)
                font.color = color
                c.font = font
                if fraction == 1:
                    c.fill = PatternFill(fill_type="solid", fgColor=f"FF{bar}")
                elif fraction:
                    # Explicit opaque endpoints keep Excel from showing a dark
                    # background in the unfilled part of a percentage bar.
                    transition_end = fraction + min(0.00001, (1 - fraction) / 2)
                    c.fill = GradientFill(degree=180, stop=(
                        Stop(f"FF{bar}", 0), Stop(f"FF{bar}", fraction),
                        Stop("FFFFFFFF", transition_end), Stop("FFFFFFFF", 1),
                    ))

    for col in range(1, n + 1):
        longest = max(len(str(r[col - 1])) for r in [*rows, totals])
        width = max(12, min(longest + 4, 36))
        ws.column_dimensions[get_column_letter(col)].width = width

    if footer:
        footer_row = header_row + len(rows) + 2
        ws.merge_cells(start_row=footer_row, start_column=1, end_row=footer_row, end_column=n)
        c = ws.cell(row=footer_row, column=1, value=footer)
        c.font = Font(name="Tahoma", size=11, bold=True, color=dark)
        c.alignment = _RIGHT
        ws.row_dimensions[footer_row].height = 23

    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
    wb.save(path)


def _finish(report, own_file, reward_id, slot, title, subject, rule, summary, headers, rows, totals, money_cols):
    req = report["req"]
    window = exact_window(req.CAMPAIGN_START, req.CAMPAIGN_END)
    now = jdatetime.datetime.now()
    updated = f"نتیجه نهایی - داده‌ها به‌روزرسانی‌شده در {_date(now)} ساعت {fa(now.strftime('%H:%M'))}"
    info = [("موضوع پاداش", subject), ("بازه پاداش", window), ("شرایط و مبلغ", rule),
            *summary, ("وضعیت داده", updated)]

    out_dir = os.path.join(os.path.dirname(os.path.abspath(own_file)), "outputs",
                           report["slot_jdt"].strftime("%Y_%m_%d_%H%M"))
    os.makedirs(out_dir, exist_ok=True)
    name = f"گزارش نهایی {title} - {short_window(req.CAMPAIGN_START, req.CAMPAIGN_END)}.xlsx"
    path = os.path.join(out_dir, name)
    _write_xlsx(path, title, info, headers, rows, totals, money_cols)

    caption = f"گزارش نهایی {title}\nموضوع: {subject}\nبازه: {window}\n📌 {updated}"
    return [
        OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=contact,
                        chat_user_id=username, contact=contact, text=caption, image=path,
                        report_destination=True)
        for contact, username in RECIPIENTS
    ]


def render_zarib(report, own_file, reward_id, slot, title, subject):
    """Ranking by ضریب وصولی with tiered commission (SPK money is میلیون تومان)."""
    b = report["builder"]
    table = report["table"]
    base = b.BASE_COMMISSION_PCT

    rows, first = [], 1
    tiers = []
    for last, inc in b.TIERS:
        tiers.append(f"رتبه {fa(first)} تا {fa(last)}: {fa(format(b.final_commission_pct(inc), 'g'))}٪")
        first = last + 1
    rule = (f"رتبه‌بندی بر اساس ضریب وصولی؛ پورسانت پایه {fa(base)}٪ و پورسانت نهایی به تفکیک رتبه: "
            + "، ".join(tiers))

    for _, r in table.iterrows():
        paid = float(r["paid"]) * 1_000_000
        final = float(r["final_commission_pct"])
        rows.append([
            int(r["rank"]), r["کارشناس"], r["supervisor"], round(float(r["paid_coe"]), 2),
            int(round(paid)), int(round(float(r["cartable_paid"]) * 1_000_000)),
            float(r["increase_pct"]), final, int(round(paid * (final - base) / 100)),
        ])
    headers = ["رتبه", "کارشناس", "سوپروایزر", "ضریب وصولی", "وصولی کل (تومان)", "وصولی کارتابلی (تومان)",
               "افزایش پورسانت (%)", "پورسانت نهایی (%)", "مبلغ مازاد بر پورسانت (تومان)"]
    extra_total = sum(r[8] for r in rows)
    totals = ["جمع", "", "", "", sum(r[4] for r in rows), sum(r[5] for r in rows), "", "", extra_total]
    summary = [("کارشناسان رتبه‌بندی‌شده", len(rows)),
               ("کارشناسان مشمول پاداش", min(len(rows), b.REWARDED_COUNT)),
               ("مجموع مازاد بر پورسانت (تومان)", extra_total)]
    return _finish(report, own_file, reward_id, slot, title, subject, rule, summary, headers, rows, totals, {5, 6, 9})


def render_prize(report, own_file, reward_id, slot, title, subject):
    """Ranking by invoice count with fixed prizes per position."""
    b = report["builder"]
    table = report["table"]
    tiers = [f"نفر {fa(first)}" + ("" if first == last else f" تا {fa(last)}") + f": {fa(f'{prize:,}')} تومان"
             for first, last, _, prize in b.TIERS]
    rule = ("رتبه‌بندی بر اساس تعداد فاکتور کارتابلی وصول‌شده شامل محصول؛ در تساوی، مبلغ فاکتور بیشتر؛ "
            "پاداش: " + "، ".join(tiers))

    rows = [[
        int(r["position"]), r["کارشناس"], r["supervisor"], r["sarparast"], int(r["invoices"]),
        int(round(float(r["amount_toman"]))), int(r["prize_toman"]),
    ] for _, r in table.iterrows()]
    headers = ["رتبه", "کارشناس", "سوپروایزر", "سرپرست", "تعداد فاکتور", "مبلغ فاکتورها (تومان)", "پاداش (تومان)"]
    prize_total = sum(r[6] for r in rows)
    totals = ["جمع", "", "", "", sum(r[4] for r in rows), sum(r[5] for r in rows), prize_total]
    summary = [("کارشناسان رتبه‌بندی‌شده", len(rows)),
               ("کارشناسان مشمول پاداش", int((table["prize_toman"] > 0).sum())),
               ("مجموع پاداش (تومان)", prize_total)]
    return _finish(report, own_file, reward_id, slot, title, subject, rule, summary, headers, rows, totals, {6, 7})
