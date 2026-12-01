"""
padash-zaribvosoli-5040-2-16aban/requirements.py

Reward: "رقابت افزایش ضریب وصولی کارشناسان ۵۰۴۰" - company 5040 (54).
User 2026-10-24: same deliverables as padash-zaribvosoli-hamkadeh-2-16aban
(comprehensive PDF + xlsx every slot, congratulation message on entering
the top 10, no per-کارشناس report), with 5040's own tiers (see builder.py).
Campaign window: 1405/08/02 16:00 -> 1405/08/16 23:59:59.

Source: SP.54.SPK, cumulative from campaign start through the slot (already
scoped server-side to the period, so builder.py never re-filters by date).

Slots (user 2026-10-24): the همکده run's slots shifted +5 minutes so the two
never collide. Its 23:59 final becomes 00:04 on 17 آبان (valid_to is
therefore 1405/08/17) - the data window is still clipped to CAMPAIGN_END.
"""

from core import context as ctx
from Rewards import _invoices as inv

# Data source (user 1405/08/18): INV_SAL invoices + SaleR sellers via
# Rewards/_invoices.py - no more SP.54.SPK (it left out لیگ هوشمند sellers).

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/02").replace(hour=16, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/16").replace(hour=23, minute=59, second=59)


def period_for_slot(slot_jdt):
    period_end = min(slot_jdt, CAMPAIGN_END)
    return CAMPAIGN_START, period_end


def get_requirements(slot_jdt):
    period_start, period_end = period_for_slot(slot_jdt)
    return inv.spk_requirements("54", period_start, period_end)
