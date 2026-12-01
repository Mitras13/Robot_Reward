"""Renewal-invoice reward, Hamkadeh, 1405/08/23 17:30 -> 21:00.

«جشنواره پاداش‌های میلیونی همکده - پاداش ویژه فاکتورهای تمدیدی» (user
1405/08/24). The reward was already over when it was built, so there are no
expert notifications - only the final report to the 4 Hamkadeh channels.

Qualifying invoice: registered («تاریخ ثبت») AND collected (fixed collection
rule) inside the window, and تمدیدی by the old renewal formula (user
1405/08/24): «آخرین مشاوره» filled in AND the customer number has no HK.EXT
ad entry in the LOOKBACK_DAYS before the collection time. Cartable and manual
invoices both count (user 1405/08/24 - renewals are mostly manual).

Downloads:
- HK.INV_SAL_HK (registration-date filtered, with the shared 15-day lookback)
- HK.EXT from LOOKBACK_DAYS before the window start (earliest collection).
"""

from core import context as ctx
from Rewards import _invoices as inv

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/23").replace(hour=17, minute=30, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/23").replace(hour=21, minute=0, second=0)

# an EXT entry within this many days before the collection time makes the
# invoice ad-attributed, not a renewal (same as the old renewal reward)
LOOKBACK_DAYS = 4


def get_requirements(slot_jdt):
    end = max(slot_jdt, CAMPAIGN_END)
    return [
        inv.invoice_requirement("HK", CAMPAIGN_START, end),
        {"downloader": "HK.EXT", "period_start": ctx.shift_days(CAMPAIGN_START, -LOOKBACK_DAYS),
         "period_end": CAMPAIGN_END},
    ]
