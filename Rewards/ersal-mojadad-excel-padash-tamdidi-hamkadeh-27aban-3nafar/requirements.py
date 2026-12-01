"""Fresh data requirements for the one-off 27 Aban final report."""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "hamkadeh-tamdid-invoices-27-aban-1405"


def get_requirements(slot_jdt):
    return final.get_requirements(SOURCE_REWARD, slot_jdt)
