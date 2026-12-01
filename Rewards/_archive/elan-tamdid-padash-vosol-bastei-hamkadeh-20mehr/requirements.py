"""
elan-tamdid-padash-vosol-bastei-hamkadeh-20mehr/requirements.py

One-off announcement (user 2026-10-12): «خبر خوب» - the per-package
وصول کارتابلی reward (padash-vosol-bastei-karshenasan-hamkadeh-19mehr) is
extended until 1405/07/20 16:00. Recipient list = every کارشناس active in
the همکده panel this month (SP.HK.SPK, 1 مهر 00:00 -> slot) - same source
as the 5040 announcements and the همکده ضریب وصولی reward's contacts.

The list is frozen to recipients_frozen.json on first build (see builder),
so a retry after an interrupted batch is the IDENTICAL batch (same run_id)
and resumes instead of resending - no second download once frozen.
"""

import os

from core import context as ctx

FROZEN_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recipients_frozen.json")

PERIOD_START = ctx.parse_jalali_date("1405/07/01").replace(hour=0, minute=0, second=0)


def get_requirements(slot_jdt):
    if os.path.exists(FROZEN_PATH):
        return []
    return [{"downloader": "SP.HK.SPK", "period_start": PERIOD_START, "period_end": slot_jdt}]
