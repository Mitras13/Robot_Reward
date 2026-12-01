"""One xlsx per recipient - see Rewards/_final_report_3nafar.py."""

from Rewards import _final_report_3nafar as final

TITLE = "رقابت ویژه ضریب وصولی کارشناسان همکده"
SUBJECT = "رقابت کارشناسان فروش همکده بر اساس ضریب وصولی و افزایش پله‌ای پورسانت"


def render(report, reward_id, slot):
    return final.render_zarib(report, __file__, reward_id, slot, TITLE, SUBJECT)
