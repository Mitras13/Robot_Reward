"""Final Excel to the three requested recipients only.

Columns don't fit render_zarib/render_prize (per-invoice prize by unit
count), so this reward has its own row layout on top of the shared _finish.
"""

from Rewards import _final_report_3nafar as final

TITLE = "پاداش ویژه فروش امروز 5040 - تونیک ضدریزش پپتید مس (۱۹ آبان)"
SUBJECT = "فاکتورهای دوعددی و سه‌عددی تونیک ضدریزش پپتید مس با ثبت و وصول کارتابلی در ۱۹ آبان"
RULE = ("هر فاکتور کارتابلی که تاریخ ثبت و تاریخ وصول آن ۱۹ آبان باشد: دوعددی (کد 9380996) "
        "۱۰۰,۰۰۰ تومان، سه‌عددی (کد 9380997) ۱۵۰,۰۰۰ تومان. همه‌ی کارشناسان 5040.")


def render(report, reward_id, slot):
    rows = [[
        int(r["position"]), r["کارشناس"], r["supervisor"], r["sarparast"], int(r["two"]), int(r["three"]),
        int(r["invoices"]), int(r["units"]), int(round(float(r["amount_toman"]))),
        int(r["prize_toman"]),
    ] for _, r in report["table"].iterrows()]
    headers = ["رتبه", "کارشناس", "سوپروایزر", "سرپرست", "فاکتور دوعددی", "فاکتور سه‌عددی",
               "تعداد کل فاکتور مشمول", "تعداد کل تونیک",
               "مبلغ فاکتورها (تومان)", "پاداش (تومان)"]
    totals = ["جمع", "", "", ""] + [sum(r[i] for r in rows) for i in range(4, 10)]
    summary = [("کارشناسان مشمول پاداش", len(rows)),
               ("فاکتورهای مشمول", report["invoices_count"]),
               ("مجموع پاداش (تومان)", report["total_prize_toman"])]
    return final._finish(report, __file__, reward_id, slot, TITLE, SUBJECT, RULE, summary,
                         headers, rows, totals, {9, 10})
