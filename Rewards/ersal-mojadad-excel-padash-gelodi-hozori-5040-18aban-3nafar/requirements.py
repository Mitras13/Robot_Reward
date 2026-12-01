"""Fresh final download nine hours after today's in-person Glodi reward ends."""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "padash-gelodi-hozori-5040-18aban"


def get_requirements(slot_jdt):
    # Same window as the source's final slot (whole of 18 Aban) - fetched
    # again at this later slot so late financial approvals are included.
    return final.get_requirements(SOURCE_REWARD, slot_jdt)
