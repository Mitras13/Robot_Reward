"""Final Excel to the three requested recipients only.

Columns don't fit render_zarib/render_prize (fixed prize per package), so the
rows come from the source reward's own expert_rows on top of the shared _finish.
"""

import importlib

from Rewards import _final_report_3nafar as final

TITLE = "پاداش ویژه فاکتورهای تمدیدی همکده - جشنواره پاداش‌های میلیونی همکده (۲۳ آبان)"
SUBJECT = "پاداش ثابت به ازای هر بسته‌ی فروخته‌شده در فاکتورهای تمدیدی همکده با ثبت و وصول در بازه"


def render(report, reward_id, slot):
    source = importlib.import_module(f"Rewards.{report['req'].__name__.split('.')[1]}.render")
    b = report["builder"]
    rule = ("ثبت و وصول فاکتور تمدیدی (کارتابلی یا دستی) در بازه؛ تمدیدی = «آخرین مشاوره» دارد و شماره در "
            f"{final.fa(report['req'].LOOKBACK_DAYS)} روز قبل از وصول از تبلیغات وارد نشده؛ پاداش هر بسته: "
            + "، ".join(f"{name} {final.fa(f'{prize:,}')}" for name, _, prize in b.PACKAGES) + " تومان")
    headers, rows, totals = source.expert_rows(report)
    summary = [("کارشناسان مشمول پاداش", report["experts_count"]),
               ("فاکتورهای تمدیدی مشمول", report["invoices_count"]),
               ("مجموع پاداش (تومان)", report["total_prize_toman"])]
    return final._finish(report, __file__, reward_id, slot, TITLE, SUBJECT, rule, summary,
                         headers, rows, totals, {6, 7, 8, 9})
