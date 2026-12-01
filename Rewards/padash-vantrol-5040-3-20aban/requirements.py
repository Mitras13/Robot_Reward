"""
padash-vantrol-5040-3-20aban/requirements.py

Reward: "پاداش ویژه کارشناسان فروش 5040 - ونترول CT-1 (اسپری تقویت موی سر)"
- company 5040 (code "54"). Campaign 1405/08/03 15:00:00 -> 1405/08/20
23:59:59 (user 2026-10-25, poster). Basis: number of collected کارتابلی
invoices containing the product (see builder.py) - same rules as
padash-gloroshen-5040-15mehr-10aban.

Source: 54.FCP (paid invoices, filtered server-side by financial-approval
date). Approval always comes after payment, so a window starting at the
campaign start already holds every invoice paid inside it; one paid before a
slot but approved later is picked up by the next slot.
Cumulative from campaign start to the slot, clamped to the campaign end.

Slots (schedule.csv, user 2026-10-25: round hours): 3 آبان 20:00; 4-13 آبان
09:00/12:00/17:00; 14-19 آبان 09:00/12:00/15:00/18:00; 20 آبان also 21:00;
final = 21 آبان 00:00 (covers the whole last day).
"""

from core import context as ctx

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/03").replace(hour=15, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/20").replace(hour=23, minute=59, second=59)


def period_end_for_slot(slot_jdt):
    return min(slot_jdt, CAMPAIGN_END)


def is_final_slot(slot_jdt):
    return slot_jdt > CAMPAIGN_END


def get_requirements(slot_jdt):
    return [
        {
            "downloader": "54.FCP",
            "period_start": CAMPAIGN_START,
            "period_end": period_end_for_slot(slot_jdt),
        },
    ]
