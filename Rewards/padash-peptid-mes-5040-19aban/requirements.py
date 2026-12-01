"""Today's copper-peptide tonic sales reward, 5040, 1405/08/19.

User 1405/08/19: «ثبت و وصول کارتابلی» - the money comes from 54.FCP, and
BOTH the registration date («تاریخ ثبت») and the collection date (fixed
rule: online -> تاریخ پرداخت, card-to-card -> تاریخ ثبت اطلاعات پرداختی)
must fall on 19 Aban. Every 5040 expert counts (in-person and remote, every
league); SaleR is not needed.

54.FCP is filtered server-side by financial-approval time. An invoice
registered on 19 Aban can't be approved before then, so the window starts at
the start of 19 Aban and runs up to the slot itself (the 3-person final
report runs next day and picks up late approvals).

Slots: 11:50 / 14:50 / 17:50 / 20:50 / 23:59 (final, the whole day) - clear
of the other rewards' slots that day.
"""

from core import context as ctx

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/19").replace(hour=0, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/19").replace(hour=23, minute=59, second=59)
FINAL_SLOT = CAMPAIGN_END.replace(second=0)


def period_end_for_slot(slot_jdt):
    if slot_jdt >= FINAL_SLOT:
        return CAMPAIGN_END
    return min(slot_jdt, CAMPAIGN_END)


def get_requirements(slot_jdt):
    end = period_end_for_slot(slot_jdt)
    return [
        {"downloader": "54.FCP", "period_start": CAMPAIGN_START, "period_end": max(slot_jdt, end)},
    ]
