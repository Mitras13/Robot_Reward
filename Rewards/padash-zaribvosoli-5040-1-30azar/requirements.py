"""Cumulative 5040 collection-coefficient reports for 1-30 Azar 1405."""

from core import context as ctx
from Rewards import _invoices as inv

CAMPAIGN_START = ctx.parse_jalali_date("1405/09/01").replace(hour=0, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/09/30").replace(hour=23, minute=59, second=59)


def period_for_slot(slot_jdt):
    period_end = min(slot_jdt, CAMPAIGN_END)
    if period_end.hour == 23 and period_end.minute == 59:
        period_end = period_end.replace(second=59)
    return CAMPAIGN_START, period_end


def get_requirements(slot_jdt):
    return inv.spk_requirements("54", *period_for_slot(slot_jdt))
