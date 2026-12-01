"""
padash-zaribvosoli-hamkadeh-2-16aban/requirements.py

Reward: "رقابت ویژه ضریب وصولی کارشناسان همکده" - company همکده (HK).
Same mechanics as padash-zaribvosoli-hamkadeh-11-25mehr (same ranking, same
20% base + 8 tiers, top 250) - user 2026-10-24. Campaign window:
1405/08/02 15:00 -> 1405/08/16 23:59:59.

Unlike the 11-25 مهر run, NO per-کارشناس report message (user 2026-10-24):
every slot sends only the comprehensive report (PDF + xlsx) to the همکده
channels + عرفان زمانی, plus a congratulation message to whoever newly
enters the top 10 (see render.py).

Cumulative: every slot ranks ضریب وصولی (paid_coe) from campaign start
through the slot itself, via SP.HK.SPK (already scoped server-side to the
period, "YYYY-MM-DD HH:MM" precision, so builder.py never re-filters).

Slots (user 2026-10-24): 2 آبان 18:00; 3-9 آبان 09/12/17; 10-15 آبان
09/12/15/18; 16 آبان 09/12/15/18/20 + 23:59 final.
"""

from core import context as ctx

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/02").replace(hour=15, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/16").replace(hour=23, minute=59, second=59)


def period_for_slot(slot_jdt):
    period_end = min(slot_jdt, CAMPAIGN_END)
    # the final 23:59 slot covers the whole last day (through 23:59:59)
    if period_end.hour == 23 and period_end.minute == 59:
        period_end = period_end.replace(second=59)
    return CAMPAIGN_START, period_end


def get_requirements(slot_jdt):
    period_start, period_end = period_for_slot(slot_jdt)
    return [
        {
            "downloader": "SP.HK.SPK",
            "period_start": period_start,
            "period_end": period_end,
        },
    ]
