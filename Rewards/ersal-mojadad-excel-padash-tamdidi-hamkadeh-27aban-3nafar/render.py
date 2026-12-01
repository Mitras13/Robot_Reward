"""Final Excel report for the three requested recipients."""

from Rewards import _final_report_3nafar as final

TITLE = "پاداش ویژه فاکتورهای تمدیدی همکده - ۲۷ آبان"
SUBJECT = "پاداش به‌ازای هر بسته در فاکتور تمدیدی وصول‌شده در بازه"


def render(report, reward_id, slot):
    rows = [
        [
            int(row["position"]),
            row["کارشناس"],
            row["supervisor"],
            row["sarparast"],
            int(row["invoices"]),
            int(row["amount_toman"]),
            int(row["commission_toman"]),
            int(row["prize_toman"]),
            int(row["income_toman"]),
        ]
        for _, row in report["table"].iterrows()
    ]
    headers = [
        "ردیف",
        "کارشناس",
        "سوپروایزر",
        "سرپرست",
        "تعداد فاکتور تمدیدی",
        "مبلغ فاکتورها (تومان)",
        "پورسانت (تومان)",
        "پاداش (تومان)",
        "جمع درآمد - پورسانت + پاداش (تومان)",
    ]
    totals = ["جمع", "", "", ""] + [sum(row[index] for row in rows) for index in range(4, 9)]
    rule = (
        "ملاک فقط تاریخ وصول در بازه است؛ فاکتور تمدیدی یعنی «آخرین مشاوره» ثبت شده و "
        "در ۴ روز پیش از وصول برای شماره مشتری ورودی تبلیغاتی HK.EXT وجود نداشته باشد. "
        "پورسانت هر بسته ۲۰٪ قیمت و پاداش طبق جدول بسته‌ها محاسبه می‌شود."
    )
    summary = [
        ("کارشناسان مشمول پاداش", report["experts_count"]),
        ("فاکتورهای تمدیدی مشمول", report["invoices_count"]),
        ("مجموع پاداش (تومان)", report["total_prize_toman"]),
        ("مجموع درآمد (تومان)", report["total_income_toman"]),
    ]
    return final._finish(
        report,
        __file__,
        reward_id,
        slot,
        TITLE,
        SUBJECT,
        rule,
        summary,
        headers,
        rows,
        totals,
        {6, 7, 8, 9},
    )
