"""
payam-karshenasan-zaribvosoli-hamkadeh-2-16aban/render.py

One personal text per کارشناس, ONLY to people currently inside the top
REWARDED_COUNT (user 2026-10-31: "فقط و فقط به افرادی که شامل پاداش میشن").
The «خروج از جمع ۲۵۰ نفر» / «خارج از ۲۵۰ نفر» texts are therefore never
sent - whoever is outside gets nothing.

Texts and logic: خانم فیضی's scenario (user 2026-10-31). Each slot compares
the current ranking with this reward's own previous slot table and sends at
most ONE message per person - the most important state, in this order:
  1. newly reached rank 1-2              -> TOP
  2. newly entered the top 250           -> ENTER
  3. moved up a tier                     -> TIER_UP
  4. moved down a tier (still in 250)    -> TIER_DOWN
  5. same tier, rank better by >= step   -> UP
  6. same tier, rank worse by >= step    -> DOWN
  otherwise nothing ("ثبات: پیام جداگانه ندهد").
  step: rank 1-20 -> 2, 21-80 -> 5, 81+ -> 10. Moves inside the top tier
  (1-2) are not reported - those people get the daily report anyway.
  UP / DOWN / TIER_DOWN have no text of their own in the همکده scenario;
  they reuse the 5040 scenario's wording (sc4 / sc5 / sc6) with همکده's
  final-commission percentages.

Slot kinds:
  20:10                -> DAILY: the full «متن اصلی ربات» to everyone in the
                          top 250 (rank 1-2 get the «دو نفر اول» version).
  first run (no previous table) -> the same full text.
  17 آبان 00:10        -> FINAL: full text as «نتیجه نهایی اولیه» (user's note:
                          the definite result comes only after data approval).
  12:10 / 16:10        -> changes only (list above).

The amount is always shown as «پاداش اضافه برآوردی» with the
«در صورت تثبیت رتبه فعلی» note (scenario rule) - same «مبلغ مازاد بر
پورسانت» as the group report's Excel.

contact = AAName (+ CONTACT_OVERRIDES from the group report), sent by the
active sender (v3 since 2026-10-31).
"""

import os
import re

import pandas as pd

from Senders.message import OutboundMessage

from . import builder as _builder
from .builder import BASE_COMMISSION_PCT, REWARDED_COUNT, TIERS, final_commission_pct
from . import requirements as _req

PLAN_NAME = "رقابت ویژه ضریب وصولی همکده"
END_TEXT = "۱۶ آبان"
DAILY_HOUR = 20

CONTACT_OVERRIDES = {
    "زهرا درویش DJ": "زهرادرویش DJ",
    "مهنازخورشیدی‌ فر DJ": "مهناز خورشیدی‌ فر DJ",
}

_SLOT_CSV_RE = re.compile(r"^\d{4}_\d{2}_\d{2}_\d{4}\.csv$")

_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
MONTH_NAMES = [
    "", "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]


# ---- formatting -----------------------------------------------------------

def fa(x):
    return str(x).translate(_FA)


def _int(x):
    return fa(f"{int(round(x)):,}")


def _pct(value):
    s = f"{value:.2f}".rstrip("0").rstrip(".")
    return f"{fa(s)}٪"


def _when(jdt):
    return f"{fa(jdt.day)} {MONTH_NAMES[jdt.month]} ساعت {fa(jdt.strftime('%H:%M'))}"


def _ranks(n):
    return f"{fa(n)} رتبه"


# ---- tiers -------------------------------------------------------------------

def _tier_index(rank):
    for i, (last_rank, _) in enumerate(TIERS):
        if rank <= last_rank:
            return i
    return None


def _distance_to_higher_tier(rank):
    """Ranks to climb to reach the next tier up, or None in the top tier."""
    i = _tier_index(rank)
    if not i:
        return None
    return rank - TIERS[i - 1][0]


def _step(rank):
    return 2 if rank <= 20 else 5 if rank <= 80 else 10


def _extra_toman(r):
    """Same «مبلغ مازاد بر پورسانت» as the group report's xlsx."""
    extra_pct = float(r["final_commission_pct"]) - BASE_COMMISSION_PCT
    return int(round(float(r["paid"]) * 1_000_000 * extra_pct / 100))


# ---- previous slot ---------------------------------------------------------

def _previous_ranks(slot_jdt):
    """{name: rank} from this reward's latest slot table strictly before this
    slot, or None on the first run."""
    out_dir = _builder._OUTPUT_DIR
    current = f"{slot_jdt.strftime('%Y_%m_%d_%H%M')}.csv"
    try:
        names = sorted(f for f in os.listdir(out_dir) if _SLOT_CSV_RE.match(f) and f < current)
    except OSError:
        return None
    if not names:
        return None
    prev = pd.read_csv(os.path.join(out_dir, names[-1]), encoding="utf-8-sig")
    return {str(row["کارشناس"]).strip(): int(row["rank"]) for _, row in prev.iterrows()}


# ---- texts -------------------------------------------------------------------

def _head(name):
    return [f"🔥 {PLAN_NAME}", f"👤 {name}", ""]


def _full_text(r, report, final=False):
    rank = int(r["rank"])
    if final:
        lines = [f"🏁 نتیجه نهایی اولیه {PLAN_NAME}", f"👤 {r['کارشناس']}",
                 f"🕒 گزارش تا: پایان {END_TEXT}"]
    else:
        lines = [f"🔥 گزارش {PLAN_NAME}", f"👤 {r['کارشناس']}",
                 f"🕒 گزارش تا: {_when(report['period_end'])}"]
    lines += [f"🏆 رتبه فعلی: {fa(rank)}", f"📊 ضریب وصولی: {_int(r['paid_coe'])}"]
    if rank <= TIERS[0][0] and not final:
        lines += [
            "",
            "🏆🔥 شما در جمع دو نفر اول رقابت هستید",
            f"افزایش پورسانت: {_pct(r['increase_pct'])}",
            f"پورسانت نهایی: {_pct(r['final_commission_pct'])}",
            f"🎁 پاداش اضافه برآوردی: {_int(_extra_toman(r))} تومان",
            "📌 پاداش فوق بر اساس آخرین گزارش و در صورت تثبیت رتبه فعلی محاسبه شده است.",
            f"جایگاه شما تا پایان {END_TEXT} متغیر است؛ برای حفظ رتبه پرقدرت ادامه دهید.",
        ]
        return "\n".join(lines)
    lines += [
        f"💰 پورسانت نهایی بر اساس رتبه فعلی: {_pct(r['final_commission_pct'])}",
        f"🎁 پاداش اضافه برآوردی: {_int(_extra_toman(r))} تومان",
    ]
    if final:
        lines += [
            "📌 این نتیجه بر اساس آخرین گزارش ثبت‌شده است و تا تأیید نهایی اطلاعات، قطعی نیست.",
            "نتیجه نهایی پس از کنترل و تأیید آمار اعلام خواهد شد.",
        ]
    else:
        lines += [
            "📌 پاداش فوق بر اساس آخرین گزارش و در صورت تثبیت رتبه فعلی محاسبه شده است.",
            "🔥 ضریب بالاتر = رتبه بهتر = پورسانت بیشتر",
        ]
    return "\n".join(lines)


def _event_text(kind, r, prev_rank):
    rank = int(r["rank"])
    pct = _pct(r["final_commission_pct"])
    dist = _distance_to_higher_tier(rank)
    lines = _head(r["کارشناس"])
    if kind == "TOP":
        lines += [
            "🏆 شما در جمع دو نفر اول رقابت قرار دارید.",
            f"رتبه: {fa(rank)}",
            f"افزایش پورسانت: {_pct(r['increase_pct'])}",
            f"پورسانت نهایی: {pct}",
            f"برای حفظ جایگاه تا پایان {END_TEXT} ادامه دهید.",
        ]
    elif kind == "ENTER":
        lines += [
            f"🎉 وارد جمع {fa(REWARDED_COUNT)} نفر برتر شدید.",
            f"رتبه فعلی: {fa(rank)}",
            f"پورسانت نهایی فعلی: {pct}",
            "برای ارتقای پله، ضریب وصولی خود را افزایش دهید.",
        ]
    elif kind == "TIER_UP":
        lines += [
            "🚀 به پله بالاتر پاداش رسیدید.",
            f"رتبه جدید: {fa(rank)}",
            f"پورسانت نهایی: {pct}",
            "جایگاه شما تا پایان طرح متغیر است.",
        ]
    elif kind == "TIER_DOWN":
        back = rank - TIERS[_tier_index(prev_rank)][0]
        lines += [
            "⚠️ پله پاداش شما تغییر کرد",
            f"رتبه قبلی: {fa(prev_rank)}",
            f"رتبه فعلی: {fa(rank)}",
            f"پورسانت نهایی فعلی: {pct}",
            f"فاصله تا برگشت به پله قبلی: {_ranks(back)}",
            "🔥 هنوز فرصت جبران دارید.",
        ]
    elif kind == "UP":
        lines += [
            "📈 رتبه شما بهتر شد",
            f"رتبه قبلی: {fa(prev_rank)}",
            f"رتبه فعلی: {fa(rank)}",
            f"شما همچنان در پله پورسانت نهایی {pct} قرار دارید.",
            f"فاصله تا پله بالاتر: {_ranks(dist)}",
            "🔥 چند وصول مؤثر می‌تواند شما را وارد پله بعدی کند.",
        ]
    elif kind == "DOWN":
        lines += [
            "🔄 جایگاه شما تغییر کرده است",
            f"رتبه قبلی: {fa(prev_rank)}",
            f"رتبه فعلی: {fa(rank)}",
            f"پله پاداش شما همچنان پورسانت نهایی {pct} است.",
            "برای جلوگیری از افت بیشتر، روی استفاده مؤثر از شماره‌ها و افزایش وصول تمرکز کنید.",
        ]
    return "\n".join(lines)


def classify(rank, prev_rank):
    """Most important change for someone now inside the top 250, or None."""
    top_last = TIERS[0][0]
    if rank <= top_last and (prev_rank is None or prev_rank > top_last):
        return "TOP"
    if prev_rank is None or prev_rank > REWARDED_COUNT:
        return "ENTER"
    now_tier, prev_tier = _tier_index(rank), _tier_index(prev_rank)
    if now_tier < prev_tier:
        return "TIER_UP"
    if now_tier > prev_tier:
        return "TIER_DOWN"
    if now_tier == 0:
        return None
    if prev_rank - rank >= _step(rank):
        return "UP"
    if rank - prev_rank >= _step(rank):
        return "DOWN"
    return None


# ---- render ------------------------------------------------------------------

def slot_kind(slot_jdt, prev):
    if slot_jdt > _req.CAMPAIGN_END:
        return "FINAL"
    if prev is None or slot_jdt.hour == DAILY_HOUR:
        return "DAILY"
    return "CHANGES"


def render(report, reward_id, slot):
    table = report["table"]
    prev = _previous_ranks(report["slot_jdt"])
    kind = slot_kind(report["slot_jdt"], prev)

    messages = []
    for _, r in table[table["rank"] <= REWARDED_COUNT].iterrows():
        name = r["کارشناس"]
        if kind == "FINAL":
            text = _full_text(r, report, final=True)
        elif kind == "DAILY":
            text = _full_text(r, report)
        else:
            prev_rank = prev.get(name)
            event = classify(int(r["rank"]), prev_rank)
            if event is None:
                continue
            text = _event_text(event, r, prev_rank)
        messages.append(OutboundMessage(
            reward_id=reward_id, slot=slot, panel_user_id=name, chat_user_id="",
            contact=CONTACT_OVERRIDES.get(name, name), text=text,
        ))
    return messages
