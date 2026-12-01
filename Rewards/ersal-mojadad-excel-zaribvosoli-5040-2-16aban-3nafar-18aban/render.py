"""One xlsx per recipient - see Rewards/_final_report_3nafar.py."""

from Rewards import _final_report_3nafar as final

TITLE = "رقابت افزایش ضریب وصولی کارشناسان 5040"
SUBJECT = "رقابت کارشناسان فروش 5040 بر اساس ضریب وصولی و افزایش پله‌ای پورسانت"


def render(report, reward_id, slot):
    return final.render_zarib(report, __file__, reward_id, slot, TITLE, SUBJECT)
