"""Fresh final download ~12 hours after the Glodi campaign ends (was 9; user 1405/08/19)."""

from Rewards import _final_report_3nafar as final

SOURCE_REWARD = "padash-gelodi-5040-13-30aban"


def get_requirements(slot_jdt):
    # FCP is filtered by financial approval time. Fetch through this report
    # slot to include invoices approved during the 12-hour closeout window;
    # the source builder still limits collection time to the campaign end.
    source = final.get_requirements(SOURCE_REWARD, slot_jdt)
    for item in source:
        item["period_end"] = slot_jdt
    return source
