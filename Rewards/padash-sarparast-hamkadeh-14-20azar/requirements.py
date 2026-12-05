from Rewards import _invoices as invoices
from core.context import parse_jalali_date

START = parse_jalali_date("1405/09/14")
CLOSE = parse_jalali_date("1405/09/21")
FINAL = CLOSE.replace(hour=12)
VPS = "HK.VPS"


def get_requirements(slot_jdt):
    end = min(slot_jdt, CLOSE)
    return [dict(downloader=VPS, period_start=START, period_end=end),
            invoices.invoice_requirement("HK", START, end)]
