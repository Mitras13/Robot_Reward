"""
gozaresh-nahaei-padash-vosol-bastei-hamkadeh-20mehr/requirements.py

One-off resend of the final manager report of
padash-vosol-bastei-karshenasan-hamkadeh-19mehr (user 2026-10-12): its
16:05 final channel PDF failed to render (too tall for a screenshot, fixed
in that reward's render.py), so this sends ONLY the 4-channel report, built
from the exact same raw HK.FCP file the 16:05 final used - so its numbers
match the personal final messages one-for-one. No new download.
"""

import os

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_PATH = os.path.join(_PROJECT_ROOT, "raw_data", "FCP", "HK", "HK_FCP_140507190000_140507201605_14050720160500.csv")


def get_requirements(slot_jdt):
    return []
