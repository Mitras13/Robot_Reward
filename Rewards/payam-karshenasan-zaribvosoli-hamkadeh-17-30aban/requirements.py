"""
payam-karshenasan-zaribvosoli-hamkadeh-17-30aban/requirements.py

Personal messages for "رقابت ویژه ضریب وصولی کارشناسان همکده" (17 to 30
آبان) - user 2026-11-08, «سناریوی ربات همکده». The channel reports stay in
padash-zaribvosoli-hamkadeh-17-30aban.

Same data and window as the channel report: SP.HK.SPK, cumulative from
1405/08/17 00:00 through the slot, clamped to 1405/08/30 23:59:59.

Slots (user: 12/15/18:30, +10 minutes so the SPK download never collides
with the channel report's slots): 12:10 and 15:10 -> changes only; 18:40 ->
full daily status to everyone in the top 180; 30 آبان also 21:40 (changes);
1 آذر 00:10 -> «نتیجه نهایی اولیه».
"""

from core import context as ctx
from Rewards import _invoices as inv

# Data source (user 1405/08/18): INV_SAL invoices + SaleR sellers via
# Rewards/_invoices.py - no more SP.HK.SPK (it left out لیگ هوشمند sellers).

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/17").replace(hour=0, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/30").replace(hour=23, minute=59, second=59)


def period_for_slot(slot_jdt):
    return CAMPAIGN_START, min(slot_jdt, CAMPAIGN_END)


def get_requirements(slot_jdt):
    period_start, period_end = period_for_slot(slot_jdt)
    return inv.spk_requirements("HK", period_start, period_end)
