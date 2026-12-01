"""Today's in-person Glodi reward, 1405/08/18.

- 54.FCP (paid invoices, filtered server-side by financial-approval time):
  the money. Collection time is applied in the builder (user 1405/08/18:
  «وصول کارتابلی امروز» = collected today, registration date irrelevant).
- 54.SaleR_54: only who counts (active, in-person, floor label).

Window is always "start of 18 Aban -> this slot"; the last slot (23:59)
covers the whole day up to 23:59:59.
"""

from core import context as ctx

CAMPAIGN_START = ctx.parse_jalali_date("1405/08/18").replace(hour=0, minute=0, second=0)
CAMPAIGN_END = ctx.parse_jalali_date("1405/08/18").replace(hour=23, minute=59, second=59)
FINAL_SLOT = CAMPAIGN_END.replace(second=0)


def period_end_for_slot(slot_jdt):
    if slot_jdt >= FINAL_SLOT:
        return CAMPAIGN_END
    return min(slot_jdt, CAMPAIGN_END)


def get_requirements(slot_jdt):
    end = period_end_for_slot(slot_jdt)
    return [
        # approval time can be later than collection time - fetch approvals
        # up to the slot itself (the 3-person final report runs next morning).
        {"downloader": "54.FCP", "period_start": CAMPAIGN_START, "period_end": max(slot_jdt, end)},
        {"downloader": "54.SaleR_54", "period_start": CAMPAIGN_START, "period_end": end},
    ]
