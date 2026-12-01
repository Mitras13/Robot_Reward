"""One-off rerun (user 2026-11-11 = 1405/08/20): عاطفه رضايی كمالی VP was
missing from the 19 آبان final report because VIP sellers were dropped by
the old in-person filter (fixed in Rewards/_invoices.in_person). Copy of
ersal-mojadad-excel-padash-gelodi-hozori-5040-18aban-3nafar: final report of
padash-gelodi-hozori-5040-18aban from a fresh download, xlsx only, to the 3
people in Rewards/_final_report_3nafar.py.
"""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "padash-gelodi-hozori-5040-18aban"


def get_requirements(slot_jdt):
    # Same window as the source's final slot (whole of 18 Aban).
    return final.get_requirements(SOURCE_REWARD, slot_jdt)
