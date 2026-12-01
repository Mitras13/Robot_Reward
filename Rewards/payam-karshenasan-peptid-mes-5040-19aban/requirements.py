"""Personal texts for today's copper-peptide tonic reward (user 1405/08/19:
«به کارشناس‌های شامل پاداش پیام بره»).

Same data and window as padash-peptid-mes-5040-19aban (delegated, not
copied). Slots are the group report's +5 minutes (11:55 / 14:55 / 17:55 /
20:55, final 20 Aban 00:05 = the whole of 19 Aban), clear of the other
rewards' 12:00 / 15:00 / 18:00 slots.
"""

import importlib

SOURCE_REWARD = "padash-peptid-mes-5040-19aban"


def source(module):
    return importlib.import_module(f"Rewards.{SOURCE_REWARD}.{module}")


def get_requirements(slot_jdt):
    return source("requirements").get_requirements(slot_jdt)
