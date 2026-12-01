"""Registration-based export also captures invoices approved after campaign end."""
from core import context as ctx
CAMPAIGN_START = ctx.parse_jalali_date("1405/08/13")
CAMPAIGN_END = CAMPAIGN_START.replace(hour=23, minute=59, second=59)
FINAL_SLOT = ctx.parse_jalali_date("1405/08/14").replace(hour=10)
def period_end_for_slot(slot_jdt):
    return min(slot_jdt, CAMPAIGN_END)
def is_final_slot(slot_jdt):
    return slot_jdt >= FINAL_SLOT
def get_requirements(slot_jdt):
    return [{"downloader": "54.FCR", "period_start": CAMPAIGN_START,
             "period_end": period_end_for_slot(slot_jdt)}]
