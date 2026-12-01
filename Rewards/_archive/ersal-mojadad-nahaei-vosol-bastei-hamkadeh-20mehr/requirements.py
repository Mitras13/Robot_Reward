"""
ersal-mojadad-nahaei-vosol-bastei-hamkadeh-20mehr/requirements.py

One-off resend (user 2026-10-12) of the 217 personal final messages of
padash-vosol-bastei-karshenasan-hamkadeh-19mehr's 16:05 slot. That batch
never went out: the sender's messenger login failed three times, each time
right after the process (re)started (outbox recovery runs at startup). This
re-submits the IDENTICAL messages from a normal mid-day slot instead -
same raw file, same final slot, so the same run_id (content fingerprint) and
the usual per-item resume protection apply. No new download.
"""

import os

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_PATH = os.path.join(_PROJECT_ROOT, "raw_data", "FCP", "HK", "HK_FCP_140507190000_140507201605_14050720160500.csv")


def get_requirements(slot_jdt):
    return []
