"""One xlsx per recipient - see Rewards/_final_report_3nafar.py."""

from Rewards import _final_report_3nafar as final

TITLE = "پاداش ویژه ونترول CT-1 (تقویت موی سر) کارشناسان 5040"
SUBJECT = "رتبه‌بندی کارشناسان فروش 5040 بر اساس فاکتورهای کارتابلی وصول‌شده ونترول CT-1"


def render(report, reward_id, slot):
    return final.render_prize(report, __file__, reward_id, slot, TITLE, SUBJECT)
