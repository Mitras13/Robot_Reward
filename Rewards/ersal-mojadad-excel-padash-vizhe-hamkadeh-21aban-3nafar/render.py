"""Final Excel to the three requested recipients only.

Columns don't fit render_zarib/render_prize (fixed prize per package), so the
rows come from the source reward's own expert_rows on top of the shared _finish.
"""

import importlib

from Rewards import _final_report_3nafar as final

TITLE = "پاداش ویژه روز ۲۱ آبان همکده - جشنواره پاداش‌های میلیونی همکده"
SUBJECT = "پاداش ثابت به ازای هر بسته‌ی فروخته‌شده در فاکتورهای کارتابلی همکده با ثبت و وصول در روز ۲۱ آبان"


def render(report, reward_id, slot):
    source = importlib.import_module(f"Rewards.{report['req'].__name__.split('.')[1]}.render")
    b = report["builder"]
    rule = ("ثبت و وصول کارتابلی فاکتور در روز ۲۱ آبان (۰۰:۰۰ تا ۲۴:۰۰)، همه‌ی کارشناسان همکده؛ پاداش هر بسته: "
            + "، ".join(f"{name} {final.fa(f'{prize:,}')}" for name, _, prize in b.PACKAGES) + " تومان")
    headers, rows, totals = source.expert_rows(report)
    summary = [("کارشناسان مشمول پاداش", report["experts_count"]),
               ("فاکتورهای مشمول", report["invoices_count"]),
               ("مجموع پاداش (تومان)", report["total_prize_toman"])]
    return final._finish(report, __file__, reward_id, slot, TITLE, SUBJECT, rule, summary,
                         headers, rows, totals, {6, 7, 8, 9})
