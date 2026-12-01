"""
payam-karshenasan-zaribvosoli-5040-2-16aban/requirements.py

Personal messages to the کارشناسان of "رقابت افزایش ضریب وصولی کارشناسان ۵۰۴۰"
(user 2026-10-31, scenarios 1-13). The group reports stay in
padash-zaribvosoli-5040-2-16aban; this reward only sends one personal text
per کارشناس and ONLY to people inside the top 500 (user: "فقط و فقط به
افرادی که شامل پاداش میشن پیام بره").

Same data and window as the group report: SP.54.SPK, cumulative from
1405/08/02 16:00 through the slot, clamped to 1405/08/16 23:59:59.

Slots (user 2026-10-31: 12/16/20 model, +15 minutes so neither the group
report's download nor the همکده messages' run collide): 12:15 and 16:15 ->
only people with a meaningful change (16 آبان 12:15 -> «روز پایانی» to
everyone); 20:15 -> the daily report to everyone in the top 500;
17 آبان 00:15 -> «پایان مسابقه، قبل از تأیید نهایی».
"""

from core import context as ctx

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/02").replace(hour=16, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/16").replace(hour=23, minute=59, second=59)


def period_for_slot(slot_jdt):
    return CAMPAIGN_START, min(slot_jdt, CAMPAIGN_END)


def get_requirements(slot_jdt):
    period_start, period_end = period_for_slot(slot_jdt)
    return [
        {
            "downloader": "SP.54.SPK",
            "period_start": period_start,
            "period_end": period_end,
        },
    ]
