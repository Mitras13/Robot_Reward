"""One personal text per کارشناس with at least one qualifying invoice in
today's copper-peptide tonic reward (padash-peptid-mes-5040-19aban).

contact = panel_user_id = «ثبت کننده» exactly as in 54.FCP, with the known
panel -> messenger name differences (same list as the other 5040 personal
rewards). Only the greeting drops the team suffix.
"""

import re

from Senders.message import OutboundMessage

CONTACT_OVERRIDES = {
    "حانیه الهیاری سوره RW": "حانیه اللهیاری سوره RW",
    "رومینا ابشاری VP": "رومینا آبشاری VP",
    "سیده مریم راجزی همدانی RW": "مریم راجزی همدانی RW",
    "شیوا سلطانی آقاگلی NP (تست)": "شیوا سلطانی آقاگلی NP",
    "مائده سالمی مشهور NP": "مائده سالمی مشهور VP",
    "ثمره حقگو RW1": "ثمره حقگو RW",
    "فاطمه موسوی RW1": "فاطمه موسوی RW",
    "نرگس مهتري علیائی RW": "نرگس مهتری علیائی RW",
}

_TEAM_SUFFIX_RE = re.compile(r"\s+[A-Za-z][A-Za-z0-9+]*(\s+\d+)?$")
_ACCOUNT_NUMBER_RE = re.compile(r"\s*\(?\d+\)?$")
_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_MONTHS = ["", "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
_RULE = "📌 ملاک پرداخت پاداش، ثبت و وصول نهایی فاکتور در کارتابل در تاریخ ۱۹ آبان است."


def _fa(value):
    return str(value).translate(_FA)


def _money(toman):
    return _fa(f"{int(toman):,}")


def _display_name(name):
    short = _TEAM_SUFFIX_RE.sub("", " ".join(str(name).split()))
    return _ACCOUNT_NUMBER_RE.sub("", short) or name


def _when(jdt):
    return f"{_fa(jdt.day)} {_MONTHS[jdt.month]} ساعت {_fa(jdt.strftime('%H:%M'))}"


def _text(row, report):
    final = report["is_final"]
    lines = [
        f"سلام {_display_name(row['کارشناس'])} عزیز 🌸",
        "",
        "🎉 پاداش ویژه فروش امروز | ۱۹ آبان - تونیک ضدریزش پپتید مس",
        "🏁 نتیجه نهایی امروز تو:" if final else f"📊 وضعیت تو تا {_when(report['period_end'])}:",
        "",
        f"🔹 فاکتور دوعددی وصول‌شده: {_fa(int(row['two']))} فاکتور",
        f"🔹 فاکتور سه‌عددی وصول‌شده: {_fa(int(row['three']))} فاکتور",
    ]
    lines += [
        f"💰 پاداش تو{'' if final else ' تا این لحظه'}: {_money(row['prize_toman'])} تومان",
        "",
        ("👏 دمت گرم، ممنون از تلاش امروزت 💪🏻" if final
         else "⏳ تا پایان امروز هر فاکتور دوعددی ۱۰۰,۰۰۰ و هر سه‌عددی ۱۵۰,۰۰۰ تومان به پاداشت اضافه می‌کنه 💪🏻"),
        "",
        _RULE,
    ]
    return "\n".join(lines)


def render(report, reward_id, slot):
    messages = []
    for _, row in report["table"].iterrows():
        if int(row["prize_toman"]) <= 0:
            continue
        name = row["کارشناس"]
        messages.append(OutboundMessage(
            reward_id=reward_id, slot=slot, panel_user_id=name, chat_user_id="",
            contact=CONTACT_OVERRIDES.get(name, name), text=_text(row, report)))
    return messages
