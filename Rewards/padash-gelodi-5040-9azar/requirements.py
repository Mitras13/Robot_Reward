from core import context
from Rewards import _invoices as inv

CAMPAIGN_START = context.parse_jalali_date("1405/09/09")
CAMPAIGN_END = CAMPAIGN_START.replace(hour=23, minute=59, second=59)


def period_end_for_slot(slot_jdt):
    return min(slot_jdt, CAMPAIGN_END)


def invoice_requirement(slot_jdt):
    return {
        "downloader": inv.INVOICES["54"],
        "period_start": CAMPAIGN_START,
        "period_end": period_end_for_slot(slot_jdt),
    }


def get_requirements(slot_jdt):
    return [
        invoice_requirement(slot_jdt),
        inv.seller_requirement("54", CAMPAIGN_START, period_end_for_slot(slot_jdt)),
    ]
