"""
ersal-mojadad-excel-zaribvosoli-hamkadeh-17-30aban-3nafar/requirements.py

One-off (user 2026-11-08 = 1405/08/17, standing rule of 1405/08/16): final
report of padash-zaribvosoli-hamkadeh-17-30aban from a fresh download, ~12
hours after it ends (1 آذر 12:30; was 9h, user 1405/08/19), xlsx only, to the 3 people in
Rewards/_final_report_3nafar.py. Enable together with the source reward;
disable after it has sent.
"""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "padash-zaribvosoli-hamkadeh-17-30aban"


def get_requirements(slot_jdt):
    return final.get_requirements(SOURCE_REWARD, slot_jdt)
