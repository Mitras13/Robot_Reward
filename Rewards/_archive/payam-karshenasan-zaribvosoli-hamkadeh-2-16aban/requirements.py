"""
payam-karshenasan-zaribvosoli-hamkadeh-2-16aban/requirements.py

Personal messages to the کارشناسان of "رقابت ویژه ضریب وصولی کارشناسان همکده"
(user 2026-10-31, خانم فیضی's scenario text). The group reports stay in
padash-zaribvosoli-hamkadeh-2-16aban; this reward only sends one personal
text per کارشناس and ONLY to people inside the top 250 (user: "فقط و فقط
به افرادی که شامل پاداش میشن پیام بره").

Same data and window as the group report: SP.HK.SPK, cumulative from
1405/08/02 15:00 through the slot, clamped to 1405/08/16 23:59:59.

Slots (user 2026-10-31: خانم فیضی's 12/16/20 model, +10 minutes so the
SP.HK.SPK download never collides with the group report's 12:00 / 20:00):
12:10 and 16:10 -> only people with a meaningful change; 20:10 -> the full
daily report to everyone in the top 250; 17 آبان 00:10 -> «نتیجه نهایی اولیه».
"""

from core import context as ctx

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/02").replace(hour=15, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/16").replace(hour=23, minute=59, second=59)


def period_for_slot(slot_jdt):
    return CAMPAIGN_START, min(slot_jdt, CAMPAIGN_END)


def get_requirements(slot_jdt):
    period_start, period_end = period_for_slot(slot_jdt)
    return [
        {
            "downloader": "SP.HK.SPK",
            "period_start": period_start,
            "period_end": period_end,
        },
    ]
