from importlib import import_module

from Rewards import _final_report_3nafar as final

from .requirements import SOURCE_REWARD


def render(report, reward_id, slot):
    source = import_module(f"Rewards.{SOURCE_REWARD}.render")
    rows = [
        [r.seller, r.supervisor, r.sarparast, int(r.invoices), int(r.singles),
         int(r.doubles), int(r.prize_toman)]
        for r in report["table"].itertuples(index=False)
    ]
    totals = ["جمع", "", "", *(sum(row[col] for row in rows) for col in range(3, 7))]
    headers = ["کارشناس", "سوپروایزر", "سرپرست", "فاکتورهای مشمول", "بسته تک‌محصولی",
               "بسته دو‌محصولی", "پاداش (تومان)"]
    return final._finish(
        report, __file__, reward_id, slot, source.TITLE,
        "پاداش فروش گلودی بر اساس ثبت و وصول فاکتور کارتابلی",
        source.RULE, [("کارشناسان مشمول پاداش", len(rows)), ("مجموع پاداش (تومان)", totals[-1])],
        headers, rows, totals, {7},
    )
