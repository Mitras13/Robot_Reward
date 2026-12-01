"""
elan-padash-jobran-ghatei-hamkadeh-21mehr/requirements.py

One-off announcement (user 2026-10-13): «پاداش ویژه جبران قطعی همکده»
(padash-jobran-ghatei-hamkadeh-21mehr, 1405/07/21 12:15 -> 15:30).
Recipient list = every کارشناس active in the همکده panel this month
(SP.HK.SPK, 1 مهر 00:00 -> slot) - copied from
elan-tamdid-padash-vosol-bastei-hamkadeh-20mehr.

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
