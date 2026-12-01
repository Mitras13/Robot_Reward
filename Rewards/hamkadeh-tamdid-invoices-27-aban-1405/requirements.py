"""Downloads for the Hamkadeh renewal-invoice reward, 27 Aban 1405."""

from core import context as ctx
from Rewards import _invoices as inv

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/27").replace(hour=18, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/28").replace(hour=0, minute=0, second=0)
LOOKBACK_DAYS = 4


def campaign_window(slot_jdt):
    start = slot_jdt.replace(day=27, hour=18, minute=0, second=0, microsecond=0)
    end = slot_jdt.replace(day=28, hour=0, minute=0, second=0, microsecond=0)
    return start, end


def get_requirements(slot_jdt):
    start, end = campaign_window(slot_jdt)
    return [
        inv.invoice_requirement("HK", start, end),
        {
            "downloader": "HK.EXT",
            "period_start": ctx.shift_days(start, -LOOKBACK_DAYS),
            "period_end": end,
        },
    ]
