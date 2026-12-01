"""
payam-karshenasan-vantrol-5040-3-20aban/requirements.py

Personal messages to the کارشناسان of the ونترول CT-1 campaign (user
2026-11-01: "برای کارشناسا پیام بره"), ONLY to the 40 prized positions. The
group PDF stays in padash-vantrol-5040-3-20aban; this reward sends one text
per prized کارشناس. Same data and window as the group report (copied
unchanged below), slots 10 minutes after the group report's (schedule.csv)
so the two downloads never collide.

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

Slots (schedule.csv): the group report's slots +10 minutes, from 10 آبان
(when personal messages were asked for): 10-13 آبان 09:10/12:10/17:10; 14-19
آبان 09:10/12:10/15:10/18:10; 20 آبان also 21:10; final = 21 آبان 00:10
(covers the whole last day).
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
