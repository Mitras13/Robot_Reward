"""
ersal-mojadad-excel-padash-vantrol-5040-3nafar/requirements.py

One-off (user 2026-11-07 = 1405/08/16): final report of padash-vantrol-5040-3-20aban
from a fresh download, 12 hours after it ends (was 9; user 1405/08/19), xlsx only, to the 3 people in
Rewards/_final_report_3nafar.py.
"""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "padash-vantrol-5040-3-20aban"


def get_requirements(slot_jdt):
    return final.get_requirements(SOURCE_REWARD, slot_jdt)
