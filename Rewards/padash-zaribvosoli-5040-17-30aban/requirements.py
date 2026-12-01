"""
padash-zaribvosoli-5040-17-30aban/requirements.py

Reward: "رقابت ویژه ضریب وصولی کارشناسان ۵۰۴۰" (17 to 30 آبان) - company
5040 (54). User 2026-11-08 (1405/08/17): same deliverables as
padash-zaribvosoli-hamkadeh-17-30aban - PDF + xlsx to the 4 5040 channels;
personal messages in payam-karshenasan-zaribvosoli-5040-17-30aban; final
xlsx in ersal-mojadad-excel-zaribvosoli-5040-17-30aban-3nafar.

Source: SP.54.SPK, cumulative from campaign start through the slot (scoped
server-side to the period, so builder.py never re-filters by date).

Slots (user): 17 آبان 12:30/15:30/19:30 (first day without the morning
slot, like همکده); 18-29 آبان 09:30/12:30/15:30/19:30; 30 آبان the same +
21:30 and 23:59 (final, covers through 23:59:59).
"""

from core import context as ctx
from Rewards import _invoices as inv

# Data source (user 1405/08/18): INV_SAL invoices + SaleR sellers via
# Rewards/_invoices.py - no more SP.54.SPK (it left out لیگ هوشمند sellers).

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
    return inv.spk_requirements("54", period_start, period_end)
