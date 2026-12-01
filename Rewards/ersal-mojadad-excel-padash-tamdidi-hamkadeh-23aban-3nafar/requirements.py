"""
ersal-mojadad-excel-padash-tamdidi-hamkadeh-23aban-3nafar/requirements.py

One-off (user 1405/08/24, standing rule of 1405/08/16): final report of
padash-tamdidi-hamkadeh-23aban from a fresh download, xlsx only, to the 3
people in Rewards/_final_report_3nafar.py. The source reward was built after
it had ended, so this runs right after the source's own final slot. Enable
together with the source reward; disable after it has sent.
"""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "padash-tamdidi-hamkadeh-23aban"


def get_requirements(slot_jdt):
    return final.get_requirements(SOURCE_REWARD, slot_jdt)
