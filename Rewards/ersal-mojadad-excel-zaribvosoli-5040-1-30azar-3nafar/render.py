"""Write the final 5040 competition workbook for the three recipients."""

import logging
import re

from Rewards import _final_report_3nafar as final

logger = logging.getLogger(__name__)

_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_TEAM_SUFFIX_RE = re.compile(r"\s+[A-Za-z][A-Za-z0-9+]*(\s+\d+)?$")
_ACCOUNT_NUMBER_RE = re.compile(r"\s*\(?\d+\)?$")

TITLE = "رقابت ویژه ضریب وصولی کارشناسان ۵۰۴۰"
SUBJECT = (
    "رتبه‌بندی کارشناسان ۵۰۴۰ بر اساس ضریب وصولی؛ حداقل ۱۰۰ میلیون تومان "
    "وصولی کارتابلی و افزایش پورسانت برای ۴۰۰ نفر برتر"
)


def _display_name(name):
    source = " ".join(str(name).split())
    short = _TEAM_SUFFIX_RE.sub("", source)
    short = _ACCOUNT_NUMBER_RE.sub("", short)
    return (short or source).translate(_FA)


def render(report, reward_id, slot):
    if report["n_qualified"] < 3:
        logger.info("Final report not queued: only %d qualified sellers; at least 3 are required.",
                    report["n_qualified"])
        return []
    builder = report["builder"]
    table = report["table"]
    tiers = []
    first = 1
    for last, increase in builder.TIERS:
        span = final.fa(first) if first == last else f"{final.fa(first)} تا {final.fa(last)}"
        commission = builder.final_commission_pct(increase)
        tiers.append(
            f"رتبه {span}: افزایش {final.fa(increase)}٪، "
            f"پورسانت نهایی {final.fa(format(commission, 'g'))}٪"
        )
        first = last + 1

    rule = (
        f"کف ورود {final.fa(builder.MIN_CARTABLE_MILLION)} میلیون تومان وصولی کارتابلی؛ "
        "رتبه‌بندی بر اساس ضریب وصولی با تعداد پاسخ‌داده‌شده بیشتر از صفر؛ "
        f"پورسانت پایه {final.fa(builder.BASE_COMMISSION_PCT)}٪؛ "
        "تساوی: وصولی کارتابلی بیشتر، سپس وصولی کل بیشتر؛ "
        "مبلغ اضافه = وصولی کل × (پورسانت نهایی − پورسانت پایه). " + "؛ ".join(tiers)
    )
    rows = []
    for _, row in table.iterrows():
        ranked = builder.has_rank(row["rank"])
        rows.append([
            int(row["rank"]) if ranked else "-",
            _display_name(row["کارشناس"]),
            _display_name(row["supervisor"]),
            round(float(row["paid_coe"]), 2),
            int(round(float(row["cartable_paid"]) * 1_000_000)),
            int(round(float(row["paid"]) * 1_000_000)),
            "عبور کرده" if ranked else "زیر کف یا ضریب نامعتبر",
            float(row["increase_pct"]),
            float(row["final_commission_pct"]),
            int(row["extra_toman"]),
        ])

    headers = [
        "رتبه", "کارشناس", "سوپروایزر", "ضریب وصولی",
        "وصولی کارتابلی (تومان)", "وصولی کل (تومان)", "وضعیت ورود",
        "افزایش پورسانت (%)", "پورسانت نهایی (%)", "مبلغ اضافه برآوردی (تومان)",
    ]
    extra_total = sum(int(row["extra_toman"]) for _, row in table.iterrows())
    totals = [
        "جمع", "", "", "",
        sum(int(round(float(value) * 1_000_000)) for value in table["cartable_paid"]),
        sum(int(round(float(value) * 1_000_000)) for value in table["paid"]),
        "", "", "", extra_total,
    ]
    summary = [
        ("کارشناسان دارای فعالیت", len(table)),
        ("عبور از کف ورود", int(report["n_qualified"])),
        ("کارشناسان مشمول پاداش", min(int(report["n_qualified"]), builder.REWARDED_COUNT)),
        ("مجموع مبلغ اضافه برآوردی (تومان)", extra_total),
    ]
    return final._finish(
        report, __file__, reward_id, slot, TITLE, SUBJECT, rule, summary,
        headers, rows, totals, {5, 6, 10},
    )
