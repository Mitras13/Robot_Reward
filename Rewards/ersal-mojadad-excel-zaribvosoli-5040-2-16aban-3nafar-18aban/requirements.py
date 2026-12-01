"""
ersal-mojadad-excel-zaribvosoli-5040-2-16aban-3nafar-18aban/requirements.py

One-off rerun (user 2026-11-09 = 1405/08/18, after محمد حسین خرقانی was found missing from the 17 آبان resend; copy of ersal-mojadad-excel-zaribvosoli-5040-2-16aban-3nafar). Originally: user 2026-11-07 = 1405/08/16 -: final report of padash-zaribvosoli-5040-2-16aban
from a fresh download, 9 hours after it ends, xlsx only, to the 3 people in
Rewards/_final_report_3nafar.py.
"""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "padash-zaribvosoli-5040-2-16aban"


def get_requirements(slot_jdt):
    return final.get_requirements(SOURCE_REWARD, slot_jdt)
