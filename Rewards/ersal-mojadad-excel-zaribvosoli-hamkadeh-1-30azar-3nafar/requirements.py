"""Fresh final report for the Azar competition, sent to the three fixed recipients."""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "padash-zaribvosoli-hamkadeh-1-30azar"


def get_requirements(slot_jdt):
    return final.get_requirements(SOURCE_REWARD, slot_jdt)
