"""
padash-jobran-ghatei-hamkadeh-21mehr/requirements.py

Reward: "پاداش ویژه جبران قطعی همکده - سه‌شنبه ۲۱ مهر" - company همکده
(HK), level کارشناس (user 2026-10-13). Compensation for the همکده outage.
One window only: 1405/07/21 12:15 -> 15:30. Same mechanics as
padash-vosol-bastei-karshenasan-hamkadeh-19mehr (same per-package prize
table, basis وصول فاکتورهای کارتابلی) - only the collection time ("تاریخ
وصول": آنلاین -> تاریخ پرداخت, کارت به کارت -> زمان ثبت اطلاعات واریزی)
must fall inside the window; registration time is NOT restricted.

Source: HK.FCP (paid + financially accepted invoices, filtered server-side
by the acceptance date). The acceptance date itself is NOT a constraint -
the download starts at the start of the campaign day (acceptance is never
before collection) and runs up to the slot itself, so the final slot (15:35,
after CAMPAIGN_END) still picks up invoices collected inside the window but
accepted after 15:30.

Slots (user 2026-10-13): 13:30 / 14:30 progress, final at 15:35.
"""

from core import context as ctx

CAMPAIGN_DAY = ctx.parse_jalali_date("1405/07/21")
CAMPAIGN_START = CAMPAIGN_DAY.replace(hour=12, minute=15, second=0)
CAMPAIGN_END = CAMPAIGN_DAY.replace(hour=15, minute=30, second=0)


def collection_end_for_slot(slot_jdt):
    return min(slot_jdt.replace(second=59), CAMPAIGN_END)


def get_requirements(slot_jdt):
    return [
        {
            "downloader": "HK.FCP",
            "period_start": CAMPAIGN_DAY.replace(hour=0, minute=0, second=0),
            "period_end": slot_jdt,
        },
    ]
