"""
padash-zaribvosoli-hamkadeh-17-30aban/requirements.py

Reward: "رقابت ویژه ضریب وصولی کارشناسان همکده" (17 to 30 آبان) - company
همکده (HK). User 2026-11-08 (1405/08/17).

This reward sends the comprehensive report (PDF + xlsx) to the 4 همکده
channels. Personal messages live in payam-karshenasan-zaribvosoli-hamkadeh-17-30aban;
the 9-hours-later final xlsx in ersal-mojadad-excel-zaribvosoli-hamkadeh-17-30aban-3nafar.

Cumulative: every slot ranks from campaign start through the slot itself,
via SP.HK.SPK (scoped server-side to the period, "YYYY-MM-DD HH:MM"
precision, so builder.py never re-filters).

Slots (user): 17 آبان 12:00/15:00/18:30 (no 09:00 on the first day - user);
18-29 آبان 09:00/12:00/15:00/18:30; 30 آبان the same + 21:30
and 23:59 (final, covers through 23:59:59).
"""

from core import context as ctx
from Rewards import _invoices as inv

# Data source (user 1405/08/18): INV_SAL invoices + SaleR sellers via
# Rewards/_invoices.py - no more SP.HK.SPK (it left out لیگ هوشمند sellers).

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/17").replace(hour=0, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/30").replace(hour=23, minute=59, second=59)


def period_for_slot(slot_jdt):
    period_end = min(slot_jdt, CAMPAIGN_END)
    # the final 23:59 slot covers the whole last day (through 23:59:59)
    if period_end.hour == 23 and period_end.minute == 59:
        period_end = period_end.replace(second=59)
    return CAMPAIGN_START, period_end


def get_requirements(slot_jdt):
    period_start, period_end = period_for_slot(slot_jdt)
    return inv.spk_requirements("HK", period_start, period_end)
