"""
gozaresh-jame-padash-zaribvosoli-hamkadeh/requirements.py

One-off comprehensive/final report of padash-zaribvosoli-hamkadeh-11-25mehr
(campaign window 1405/07/11 -> 1405/07/25 23:59:59). User 2026-10-18: the
campaign's last day (25 مهر) ran into the messenger outage - its 09:00 slot
delivered 0/479 and the reward was disabled before reaching its later slots,
including the true final (23:59, "نتیجه نهایی") one. This report pulls the
SAME campaign window via the source reward's own requirements - always
through CAMPAIGN_END regardless of when this itself runs - so it can never
disagree with what کارشناسان were (or should have been) told, and is sent
once to the group channels the user named (see render.py).
"""

import importlib

SOURCE_REWARD = "padash-zaribvosoli-hamkadeh-11-25mehr"

_src = importlib.import_module(f"Rewards.{SOURCE_REWARD}.requirements")
CAMPAIGN_START = _src.CAMPAIGN_START
CAMPAIGN_END = _src.CAMPAIGN_END


def get_requirements(slot_jdt):
    return _src.get_requirements(CAMPAIGN_END)
