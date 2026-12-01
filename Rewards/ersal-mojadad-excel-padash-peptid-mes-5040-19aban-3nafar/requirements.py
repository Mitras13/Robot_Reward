"""Fresh final download ~12 hours after today's copper-peptide tonic reward
ends (user 1405/08/19: the 3-person final report now goes 12 hours after the
end instead of 9; 12:20 keeps it clear of the 12:00 daily reports).

xlsx only, to the 3 people in Rewards/_final_report_3nafar.py.
"""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "padash-peptid-mes-5040-19aban"


def get_requirements(slot_jdt):
    # The source already fetches 54.FCP approvals up to the slot itself, so
    # invoices approved late are included; collection/registration stay on 19 Aban.
    return final.get_requirements(SOURCE_REWARD, slot_jdt)
