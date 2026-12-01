"""
ersal-mojadad-excel-zaribvosoli-hamkadeh-2-16aban-3nafar/requirements.py

One-off (user 2026-11-07 = 1405/08/16): final report of padash-zaribvosoli-hamkadeh-2-16aban
from a fresh download, 9 hours after it ends, xlsx only, to the 3 people in
Rewards/_final_report_3nafar.py.
"""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "padash-zaribvosoli-hamkadeh-2-16aban"


def get_requirements(slot_jdt):
    return final.get_requirements(SOURCE_REWARD, slot_jdt)
