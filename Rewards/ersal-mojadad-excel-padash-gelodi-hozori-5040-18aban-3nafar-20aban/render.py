"""Final Excel to the three requested recipients only.

Columns don't fit render_zarib/render_prize (above-average rule, no tiers),
so this reward has its own row layout on top of the shared _finish.
"""

from Rewards import _final_report_3nafar as final

TITLE = "پاداش ویژه امروز کارشناسان حضوری 5040 - کرم گلودی"
SUBJECT = "کارشناسان حضوری (همکف، منفی یک و VIP) با وصول کارتابلی بالاتر از میانگین وصولی سالن حضوری"


def render(report, reward_id, slot):
    table = report["table"]
    average = int(round(report["average_toman"]))
    rule = (f"کارشناسان حضوری (همکف، منفی یک و VIP) که مبلغ وصول کارتابلی ۱۸ آبان آن‌ها بالاتر از "
            f"میانگین سالن ({final.fa(f'{average:,}')} تومان، بین کارشناسان دارای وصولی) باشد، "
            f"یک عدد کرم رفع فوری چین و چروک گلودی هدیه می‌گیرند.")
    rows = [[
        int(r["position"]), r["کارشناس"], r["floor"], r["supervisor"], r["sarparast"],
        int(r["count"]), int(round(float(r["amount_toman"]))),
        "کرم گلودی" if r["above"] else "-",
    ] for _, r in table.iterrows()]
    headers = ["رتبه", "کارشناس", "سالن", "سوپروایزر", "سرپرست", "تعداد وصولی کارتابلی",
               "مبلغ وصولی کارتابلی (تومان)", "هدیه"]
    winners = int(table["above"].sum())
    totals = ["جمع", "", "", "", "", sum(r[5] for r in rows), sum(r[6] for r in rows), f"{winners} عدد"]
    summary = [("میانگین وصولی سالن حضوری (تومان)", average),
               ("کارشناسان حضوری دارای وصولی", len(rows)),
               ("کارشناسان مشمول هدیه", winners)]
    return final._finish(report, __file__, reward_id, slot, TITLE, SUBJECT, rule, summary,
                         headers, rows, totals, {7})
