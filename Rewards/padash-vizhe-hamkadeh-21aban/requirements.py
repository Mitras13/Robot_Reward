"""Special-day reward, Hamkadeh, the whole of 1405/08/21 (user 1405/08/24).

«پاداش ویژه روز ۲۱ آبان (جشنواره پاداش‌های میلیونی همکده)». The reward was
already over when it was built - only the final report to the 4 Hamkadeh
channels (plus the 3-person final xlsx).

Qualifying invoice: cartable, registered («تاریخ ثبت») AND collected (fixed
collection rule) on 21 Aban. Every Hamkadeh expert counts. HK.INV_SAL_HK
only (registration-date filtered, shared 15-day lookback).
"""

from core import context as ctx
from Rewards import _invoices as inv

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/21").replace(hour=0, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/21").replace(hour=23, minute=59, second=59)


def get_requirements(slot_jdt):
    return [inv.invoice_requirement("HK", CAMPAIGN_START, max(slot_jdt, CAMPAIGN_END))]
