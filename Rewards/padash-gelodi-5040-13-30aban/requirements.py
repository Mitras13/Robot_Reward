"""Cumulative 5040 FCP data for the Glodi campaign, 1405/08/13-30."""

from core import context as ctx

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/13").replace(hour=0, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/30").replace(hour=23, minute=59, second=59)
FINAL_SLOT = CAMPAIGN_END.replace(second=0)


def period_end_for_slot(slot_jdt):
    if slot_jdt >= FINAL_SLOT:
        return CAMPAIGN_END
    return min(slot_jdt, CAMPAIGN_END)


def get_requirements(slot_jdt):
    return [{
        "downloader": "54.FCP",
        "period_start": CAMPAIGN_START,
        "period_end": period_end_for_slot(slot_jdt),
    }]
