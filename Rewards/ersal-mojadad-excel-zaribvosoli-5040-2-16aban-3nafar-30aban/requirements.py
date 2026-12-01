"""Fresh final report of the archived 2-16 Aban 5040 competition."""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "padash-zaribvosoli-5040-2-16aban"


def get_requirements(slot_jdt):
    return final.get_requirements(SOURCE_REWARD, slot_jdt)
