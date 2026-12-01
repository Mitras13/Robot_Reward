"""
payam-karshenasan-zaribvosoli-5040-17-30aban/requirements.py

Personal messages for "رقابت ویژه ضریب وصولی کارشناسان ۵۰۴۰" (17 to 30
آبان) - user 2026-11-08, «سناریوی ربات ۵۰۴۰». Channel reports stay in
padash-zaribvosoli-5040-17-30aban.

Same data and window: SP.54.SPK, cumulative from 1405/08/17 00:00 through
the slot, clamped to 1405/08/30 23:59:59.

Slots: the channel report's 12:30/15:30/19:30 +10 minutes (changes at 12:40
and 15:40, full daily status at 19:40); 30 آبان also 21:50 (changes - kept
off همکده's 21:40); 1 آذر 00:20 -> «نتیجه نهایی اولیه».
"""

from core import context as ctx
from Rewards import _invoices as inv

# Data source (user 1405/08/18): INV_SAL invoices + SaleR sellers via
# Rewards/_invoices.py - no more SP.54.SPK (it left out لیگ هوشمند sellers).

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/17").replace(hour=0, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/30").replace(hour=23, minute=59, second=59)


def period_for_slot(slot_jdt):
    return CAMPAIGN_START, min(slot_jdt, CAMPAIGN_END)


def get_requirements(slot_jdt):
    period_start, period_end = period_for_slot(slot_jdt)
    return inv.spk_requirements("54", period_start, period_end)
