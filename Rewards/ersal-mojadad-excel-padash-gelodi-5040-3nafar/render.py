"""Sends one final Excel report to each of the three requested recipients."""

from Rewards import _final_report_3nafar as final

TITLE = "پاداش ویژه کرم رفع فوری چین و چروک گلودی کارشناسان فروش 5040"
SUBJECT = "رتبه‌بندی کارشناسان فروش 5040 بر اساس فاکتورهای کارتابلی وصول‌شده کرم گلودی"


def render(report, reward_id, slot):
    return final.render_prize(report, __file__, reward_id, slot, TITLE, SUBJECT)
