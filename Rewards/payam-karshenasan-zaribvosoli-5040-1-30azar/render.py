"""Render the Azar 5040 personal-message scenario."""

import os
import re

import pandas as pd

from Senders.message import OutboundMessage

from . import builder
from . import requirements

PLAN_NAME = "پاداش ویژه آذر"
COMPANY_NAME = "۵۰۴۰"
DISCLAIMER = "رتبه و پاداش تا پایان ماه موقت هستند."
DAILY_HOUR = 17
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

_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_TEAM_SUFFIX_RE = re.compile(r"\s+[A-Za-z][A-Za-z0-9+]*(\s+\d+)?$")
_ACCOUNT_NUMBER_RE = re.compile(r"\s*\(?\d+\)?$")
_MONTHS = ["", "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
           "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
_SLOT_CSV_RE = re.compile(r"^\d{4}_\d{2}_\d{2}_\d{4}\.csv$")


def fa(value):
    return str(value).translate(_FA)


def _display_name(name):
    source = " ".join(str(name).split())
    short = _TEAM_SUFFIX_RE.sub("", source)
    short = _ACCOUNT_NUMBER_RE.sub("", short)
    return (short or source).translate(_FA)


def _int(value):
    return fa(f"{int(round(float(value))):,}")


def _pct(value):
    text = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return f"{fa(text)}٪"


def _toman(million):
    return f"{_int(float(million) * 1_000_000)} تومان"


def _when(jdt):
    return f"{fa(jdt.day)} {_MONTHS[jdt.month]} ساعت {fa(jdt.strftime('%H:%M'))}"


def _in_reward(rank):
    return builder.has_rank(rank) and rank <= builder.REWARDED_COUNT


def _near_limit(rank):
    return 2 if rank <= 25 else 5 if rank <= 100 else 10


def _previous_ranks(slot_jdt):
    out_dir = builder._OUTPUT_DIR
    if not os.path.isdir(out_dir):
        return None
    current = f"{slot_jdt.strftime('%Y_%m_%d_%H%M')}.csv"
    names = sorted(f for f in os.listdir(out_dir) if _SLOT_CSV_RE.match(f) and f < current)
    if not names:
        return None
    previous = pd.read_csv(os.path.join(out_dir, names[-1]), encoding="utf-8-sig")
    return {
        str(row["کارشناس"]).strip(): int(row["rank"]) if builder.has_rank(row["rank"]) else None
        for _, row in previous.iterrows()
    }


def _status_fields(row):
    rank = int(row["rank"]) if builder.has_rank(row["rank"]) else None
    return [
        (f"رتبه فعلی: {fa(rank)}" if rank is not None
         else "رتبه فعلی: هنوز حدنصاب ورود به رتبه‌بندی را ندارید"),
        f"ضریب وصولی: {_int(row['paid_coe'])}",
        f"وصولی کارتابلی: {_toman(row['cartable_paid'])}",
        f"وصولی کل (کارتابلی و دستی): {_toman(row['paid'])}",
        f"افزایش پورسانت: {_pct(row['increase_pct'])}",
        f"پورسانت نهایی: {_pct(row['final_commission_pct'])}",
        f"💰 مبلغ اضافه برآوردی: {_int(row['extra_toman'])} تومان",
    ]


def _qualification_lines(row):
    gap = int(row["floor_gap_toman"])
    minimum = _toman(builder.MIN_CARTABLE_MILLION)
    if gap > 0:
        lines = [
            f"هنوز مشمول پاداش نیستی؛ برای حداقل وصولی کارتابلی {minimum}، "
            f"{_int(gap)} تومان فاصله داری.",
        ]
    else:
        lines = [
            f"حداقل وصولی کارتابلی {minimum} را داری، اما ضریب وصولی مثبت برای رتبه‌بندی ثبت نشده است.",
        ]
    if float(row["paid_coe"]) <= 0:
        lines.append("ضریب وصولی نیز باید مثبت باشد تا مشمول پاداش شوی.")
    lines.append("با کمی تلاش می‌توانی به حدنصاب ورود به پاداش برسی.")
    return lines


def _wrap(name, body):
    return "\n".join([f"🏆 {PLAN_NAME} | {COMPANY_NAME}", f"👤 {name}", "", *body, "", f"📌 {DISCLAIMER}"])


def _daily_text(row, report, final=False):
    rank = int(row["rank"]) if builder.has_rank(row["rank"]) else None
    name = _display_name(row["کارشناس"])
    if final:
        if rank is not None:
            rank_text = f"رتبه نهایی: {fa(rank)}"
        else:
            rank_text = "رتبه نهایی: بدون رتبه"
        body = [
            "✅ نتیجه نهایی پاداش آذر | ۵۰۴۰",
            f"👤 {name}",
            f"🏅 {rank_text}",
            f"🎁 درصد پورسانت تأییدشده: {_pct(row['final_commission_pct'])}",
            f"💵 پاداش اضافه تأییدشده: {_int(row['extra_toman'])} تومان",
            "📅 دوره محاسبه: ۱ تا ۳۰ آذر",
            "از تلاش شما سپاسگزاریم.",
        ]
        return "\n".join(body)

    head = "📊 وضعیت عملکرد شما"
    body = [f"🏆 {PLAN_NAME} | {COMPANY_NAME}", f"👤 {name}", head]
    if rank is None:
        body.extend([
            f"💰 وصولی شما: {_toman(row['cartable_paid'])}",
            f"📈 ضریب وصولی: {_int(row['paid_coe'])}",
            "🎯 برای بهتر شدن نتیجه، تلاش کنید از شماره‌های پاسخ‌داده‌شده وصولی بیشتری داشته باشید.",
            f"🕒 اطلاعات تا {_when(report['period_end'])}",
        ])
        return "\n".join(body)
    if not _in_reward(rank):
        body.extend([
            f"🏅 رتبه فعلی: {fa(rank)}",
            f"💰 وصولی شما: {_toman(row['cartable_paid'])}",
            f"📈 ضریب وصولی: {_int(row['paid_coe'])}",
            "🎯 هدف بعدی: رسیدن به جمع ۴۰۰ نفر برتر",
            "با رسیدن به رتبه ۴۰۰ یا بهتر و برقرار بودن شرایط طرح، امکان دریافت پاداش اضافه فراهم می‌شود.",
            "💪 روی افزایش وصولی از شماره‌های پاسخ‌داده‌شده تمرکز کنید تا شانس بهبود رتبه بیشتر شود.",
            f"🕒 اطلاعات تا {_when(report['period_end'])}",
        ])
        return "\n".join(body)

    body = [
        "🏆 وضعیت پاداش آذر | ۵۰۴۰",
        f"👤 {name}",
        f"🏅 رتبه فعلی: {fa(rank)}",
        f"📈 ضریب وصولی: {_int(row['paid_coe'])}",
        f"💰 وصولی شما: {_toman(row['cartable_paid'])}",
        f"🎁 پورسانت فعلی با پاداش: {_pct(row['final_commission_pct'])}",
        f"💵 درآمد اضافه احتمالی: {_int(row['extra_toman'])} تومان",
    ]
    if rank == 1:
        body.append("🎯 هدف بعدی: حفظ جایگاه")
    elif rank <= builder.REWARDED_COUNT:
        index = builder.tier_index(rank)
        if index > 0:
            border, increase = builder.TIERS[index - 1]
            body.append(
                f"🎯 هدف بعدی: رتبه {fa(border)} یا بهتر؛ "
                f"پورسانت آن پله {_pct(builder.final_commission_pct(increase))} است."
            )
        else:
            body.append("🎯 هدف بعدی: حفظ جایگاه")
    body.extend([
        f"🕒 اطلاعات تا {_when(report['period_end'])}",
        "📌 نتیجه تا پایان ماه موقت است.",
    ])
    return "\n".join(body)


def _event_text(kind, row, previous_rank):
    rank = int(row["rank"]) if builder.has_rank(row["rank"]) else None
    name = _display_name(row["کارشناس"])
    if kind == "FIRST":
        return "\n".join([
            "🎉 تبریک! در حال حاضر در محدوده پاداش آذر هستید.",
            f"🏆 {COMPANY_NAME} | 👤 {name}",
            f"🏅 رتبه فعلی: {fa(rank)}",
            f"📈 ضریب وصولی: {_int(row['paid_coe'])}",
            f"💰 وصولی شما: {_toman(row['cartable_paid'])}",
            f"🎁 پورسانت فعلی با پاداش: {_pct(row['final_commission_pct'])}",
            f"💵 درآمد اضافه احتمالی: {_int(row['extra_toman'])} تومان",
            "🎯 هدف بعدی: حفظ جایگاه",
            "📌 رتبه و پاداش تا پایان ماه موقت هستند.",
        ])
    if kind == "TOP_ENTER":
        return "\n".join([
            f"🏆 تبریک! به جمع برترین‌های {COMPANY_NAME} رسیدید.",
            f"👤 {name}",
            f"🏅 جایگاه فعلی: {fa(rank)}",
            f"🎁 پورسانت فعلی با پاداش: {_pct(row['final_commission_pct'])}",
            f"💵 درآمد اضافه احتمالی: {_int(row['extra_toman'])} تومان",
            "🎯 حفظ جایگاه",
            "📌 رتبه تا پایان ماه قطعی نیست.",
        ])
    if kind == "ENTER":
        body = [
            "🎉 خبر خوب! دوباره در محدوده پاداش قرار گرفتید." if previous_rank is not None
            else "🎉 تبریک! در حال حاضر در محدوده پاداش آذر هستید.",
            f"🏆 {COMPANY_NAME} | 👤 {name}",
            f"🏅 رتبه فعلی: {fa(rank)}",
            f"🎁 پورسانت فعلی با پاداش: {_pct(row['final_commission_pct'])}",
            f"💵 درآمد اضافه احتمالی: {_int(row['extra_toman'])} تومان",
        ]
        if rank == 1:
            body.append("🎯 هدف بعدی: حفظ جایگاه")
        elif rank <= 400:
            index = builder.tier_index(rank)
            if index > 0:
                border, increase = builder.TIERS[index - 1]
                body.append(
                    f"🎯 هدف بعدی: رتبه {fa(border)} یا بهتر؛ "
                    f"پورسانت آن پله {_pct(builder.final_commission_pct(increase))} است."
                )
        body.append("📌 رتبه و مبلغ تا پایان ماه موقت هستند.")
        return "\n".join(body)
    if kind == "REENTER":
        return "\n".join([
            "🎉 خبر خوب! دوباره در محدوده پاداش قرار گرفتید.",
            f"🏆 {COMPANY_NAME} | {name}",
            f"🏅 رتبه فعلی: {fa(rank)}",
            f"🎁 پورسانت فعلی با پاداش: {_pct(row['final_commission_pct'])}",
            f"💵 درآمد اضافه احتمالی: {_int(row['extra_toman'])} تومان",
            "📌 رتبه و مبلغ تا پایان ماه موقت هستند.",
        ])
    if kind == "TIER_UP":
        previous_increase = builder.TIERS[builder.tier_index(previous_rank)][1]
        return "\n".join([
            "🚀 تبریک! به پله پاداش بالاتر رسیدید.",
            f"🏆 پاداش آذر | {COMPANY_NAME}",
            f"🏅 رتبه قبلی: {fa(previous_rank)} | رتبه فعلی: {fa(rank)}",
            f"💰 پورسانت قبلی: {_pct(builder.final_commission_pct(previous_increase))}",
            f"🎁 پورسانت فعلی: {_pct(row['final_commission_pct'])}",
            f"💵 درآمد اضافه احتمالی فعلی: {_int(row['extra_toman'])} تومان",
            "🎯 حفظ جایگاه" if rank == 1 else "🎯 هدف بعدی: رتبه پله بالاتر یا بهتر",
            "📌 این وضعیت تا پایان ماه ممکن است تغییر کند.",
        ])
    if kind == "TIER_DOWN":
        previous_last = builder.TIERS[builder.tier_index(previous_rank)][0]
        return "\n".join([
            "🔄 جایگاه شما تغییر کرده است",
            f"🏆 آذر | {COMPANY_NAME}",
            f"🏅 رتبه فعلی: {fa(rank)}",
            f"🎁 پورسانت فعلی: {_pct(row['final_commission_pct'])}",
            "با تغییر رتبه‌های رقابت، پله پاداش شما تغییر کرده است.",
            f"🎯 برای بازگشت به پله قبلی، هدف رتبه {fa(previous_last)} یا بهتر است.",
            "💪 تا پایان ماه فرصت تغییر جایگاه وجود دارد.",
            "📌 رتبه‌ها موقت هستند.",
        ])
    if kind == "RANK_UP":
        return "\n".join([
            "📈 رتبه شما بهتر شده است.",
            f"🏆 {COMPANY_NAME} | {name}",
            f"🏅 رتبه قبلی: {fa(previous_rank)} | رتبه فعلی: {fa(rank)}",
            f"🎁 پورسانت فعلی با پاداش: {_pct(row['final_commission_pct'])}",
            "🎯 با رسیدن به مرز پله بالاتر، پورسانت آن پله بهتر می‌شود.",
            "💪 روی افزایش وصولی نسبت به شماره‌های پاسخ‌داده‌شده تمرکز کنید.",
        ])
    if kind == "NEAR":
        index = builder.tier_index(rank)
        border, increase = builder.TIERS[index - 1]
        return "\n".join([
            "📈 رتبه شما بهتر شده است.",
            f"🏆 {COMPANY_NAME} | {name}",
            f"🏅 رتبه فعلی: {fa(rank)}",
            f"🎁 پورسانت فعلی: {_pct(row['final_commission_pct'])}",
            f"🎯 با رسیدن به رتبه {fa(border)} یا بهتر، "
            f"پورسانت این پله به {_pct(builder.final_commission_pct(increase))} می‌رسد.",
            "💪 روی افزایش وصولی نسبت به شماره‌های پاسخ‌داده‌شده تمرکز کنید.",
        ])
    if kind == "EXIT":
        return "\n".join([
            "📊 وضعیت جدید پاداش آذر | ۵۰۴۰",
            f"👤 {name}",
            f"🏅 رتبه فعلی: {fa(rank)}" if rank is not None else "🏅 رتبه فعلی: معتبر نیست",
            f"📈 ضریب وصولی: {_int(row['paid_coe'])}",
            f"💰 وصولی شما: {_toman(row['cartable_paid'])}",
            "در وضعیت فعلی، پاداش اضافه رتبه‌ای برای شما محاسبه نمی‌شود.",
            "🎯 هدف: بازگشت به جمع ۴۰۰ نفر برتر، با حفظ سایر شرایط طرح.",
            "💪 با افزایش وصولی نسبت به شماره‌های پاسخ‌داده‌شده، شانس بهبود رتبه بیشتر می‌شود.",
            "📌 وضعیت تا پایان ماه قابل تغییر است.",
        ])
    raise ValueError(f"Unknown personal-message event: {kind}")


def _classify(rank, previous_rank):
    if not _in_reward(rank):
        if _in_reward(previous_rank):
            return "EXIT"
        return None
    if previous_rank is not None and not _in_reward(previous_rank):
        return "REENTER"
    if not _in_reward(previous_rank):
        return "ENTER"
    if rank <= 10 and previous_rank > 10:
        return "TOP_ENTER"
    current_tier = builder.tier_index(rank)
    previous_tier = builder.tier_index(previous_rank)
    if current_tier < previous_tier:
        return "TIER_UP"
    if current_tier > previous_tier:
        return "TIER_DOWN"
    if rank < previous_rank:
        return "RANK_UP"
    if current_tier > 0 and builder.distance_to_next_tier(rank) <= _near_limit(rank):
        return "NEAR"
    return None


def _missing_exit_text(name, previous_rank):
    rank_text = fa(previous_rank)
    return "\n".join([
        "📊 وضعیت جدید پاداش آذر | ۵۰۴۰",
        f"👤 {_display_name(name)}",
        f"🏅 رتبه قبلی: {rank_text}",
        "در گزارش فعلی برای این فرد فعالیت یا رتبه معتبر ثبت نشده است.",
        "در وضعیت فعلی، پاداش اضافه رتبه‌ای محاسبه نمی‌شود.",
        "🎯 هدف: بازگشت به جمع ۴۰۰ نفر برتر، با حفظ سایر شرایط طرح.",
        "📌 وضعیت تا پایان ماه قابل تغییر است.",
    ])


def render(report, reward_id, slot):
    previous = _previous_ranks(report["slot_jdt"])
    is_final = report["slot_jdt"] > requirements.CAMPAIGN_END
    messages = []
    current_names = set()

    for _, row in report["table"].iterrows():
        name = row["کارشناس"]
        current_names.add(name)
        rank = int(row["rank"]) if builder.has_rank(row["rank"]) else None
        previous_rank = previous.get(name) if previous is not None else None
        event = _classify(rank, previous_rank) if previous is not None else None
        text = (_event_text(event, row, previous_rank) if event
                else _daily_text(row, report, final=is_final))
        messages.append(OutboundMessage(
            reward_id=reward_id,
            slot=slot,
            panel_user_id=name,
            chat_user_id="",
            contact=CONTACT_OVERRIDES.get(name, name),
            text=text,
        ))
    if previous is not None:
        for name, previous_rank in previous.items():
            if name not in current_names and _in_reward(previous_rank):
                text = _missing_exit_text(name, previous_rank)
                messages.append(OutboundMessage(
                    reward_id=reward_id,
                    slot=slot,
                    panel_user_id=name,
                    chat_user_id="",
                    contact=CONTACT_OVERRIDES.get(name, name),
                    text=text,
                ))
    return messages
