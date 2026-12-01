"""Send the fresh Excel report only when the requested expert is present."""

from Rewards import _final_report_3nafar as final

TITLE = "رقابت افزایش ضریب وصولی کارشناسان 5040"
SUBJECT = "رقابت کارشناسان فروش 5040 بر اساس ضریب وصولی و افزایش پله‌ای پورسانت"
_EXPECTED_NAME = "محمدحسینخرقانی"


def _normalise_name(value):
    name = str(value).replace("ي", "ی").replace("ك", "ک").replace("\u200c", "")
    return "".join(name.split())


def render(report, reward_id, slot):
    experts = report["table"]["کارشناس"]
    if not any(_EXPECTED_NAME in _normalise_name(name) for name in experts):
        raise ValueError("Muhammad Hossein Kharaqani is missing from the rebuilt ranking; report not sent")
    return final.render_zarib(report, __file__, reward_id, slot, TITLE, SUBJECT)
