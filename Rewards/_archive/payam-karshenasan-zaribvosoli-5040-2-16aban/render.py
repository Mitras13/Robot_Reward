"""
payam-karshenasan-zaribvosoli-5040-2-16aban/render.py

One personal text per کارشناس, ONLY to people currently inside the top
REWARDED_COUNT (user 2026-10-31: "فقط و فقط به افرادی که شامل پاداش میشن").
Scenario 7 («خروج از جمع ۵۰۰ نفر») is therefore never sent - whoever is
outside gets nothing.

Texts: the user's 13 scenarios (2026-10-31). Each slot compares the current
ranking with this reward's own previous slot table and sends at most ONE
message per person (same priority logic as the همکده scenario):
  1. newly reached rank 1-3                    -> sc9
  2. newly entered the top 500                 -> sc2
  3. newly entered the top 20 (from below)     -> sc8
  4. moved up a tier                           -> sc3
  5. moved down a tier (still in 500)          -> sc6
  6. same tier, rank better by >= step         -> sc11 if near the next tier
                                                  (<= max(3, rank/10) ranks), else sc4
  7. same tier, rank worse by >= step          -> sc5
  otherwise nothing. step: rank 1-20 -> 2, 21-80 -> 5, 81+ -> 10. Moves
  inside the top tier (1-3) are not reported - they get sc10 every evening.

Slot kinds:
  first run (no previous table) -> sc1 (headline without «آغاز شد»: the
                          bot starts on 9 آبان, a week into the competition).
  20:15                -> daily report to everyone in the top 500: sc10 for
                          rank 1-3 who already were 1-3, sc9 for a new top 3,
                          and sc1's body as «گزارش روزانه» for the rest.
  16 آبان 12:15        -> sc12 «روز پایانی» to everyone in the top 500.
  17 آبان 00:15        -> sc13 «پایان مسابقه، قبل از تأیید نهایی».
  12:15 / 16:15        -> changes only (list above).

Only «افزایش پورسانت» percentages are shown (the scenarios never show the
final commission, so the unconfirmed 15% base never reaches a کارشناس).

contact = AAName (+ CONTACT_OVERRIDES from the group report), sent by the
active sender (v3 since 2026-10-31).
"""

import os
import re

import pandas as pd

from Senders.message import OutboundMessage

from . import builder as _builder
from .builder import REWARDED_COUNT, TIERS
from . import requirements as _req

PLAN_NAME = "رقابت ویژه ضریب وصولی ۵۰۴۰"
DAILY_HOUR = 20
LAST_DAY = 16
LAST_DAY_HOUR = 12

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

_SLOT_CSV_RE = re.compile(r"^\d{4}_\d{2}_\d{2}_\d{4}\.csv$")

_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


# ---- formatting -----------------------------------------------------------

def fa(x):
    return str(x).translate(_FA)


def _int(x):
    return fa(f"{int(round(x)):,}")


def _pct(value):
    s = f"{value:.2f}".rstrip("0").rstrip(".")
    return f"{fa(s)}٪"


def _ranks(n):
    return f"{fa(n)} رتبه"


# ---- tiers -------------------------------------------------------------------

def _tier_index(rank):
    for i, (last_rank, _) in enumerate(TIERS):
        if rank <= last_rank:
            return i
    return None


def _next_tier(rank):
    """(boundary rank of the next tier up, its increase %), or None in the top tier."""
    i = _tier_index(rank)
    if not i:
        return None
    return TIERS[i - 1]


def _distance_to_higher_tier(rank):
    nxt = _next_tier(rank)
    return None if nxt is None else rank - nxt[0]


def _step(rank):
    return 2 if rank <= 20 else 5 if rank <= 80 else 10


def _near_next_tier(rank):
    d = _distance_to_higher_tier(rank)
    return d is not None and d <= max(3, rank // 10)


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

def _distance_line(rank, label="فاصله تا پله بعدی"):
    d = _distance_to_higher_tier(rank)
    return [] if d is None else [f"{label}: {_ranks(d)}"]


def text_for(kind, r, prev_rank):
    name = r["کارشناس"]
    rank = int(r["rank"])
    coe = _int(r["paid_coe"])
    pct = _pct(r["increase_pct"])
    head = [f"🏆 {PLAN_NAME}", f"👤 {name}", ""]

    if kind == "sc1":
        lines = [f"🏆 {PLAN_NAME}", name, f"رتبه فعلی شما: {fa(rank)}", f"ضریب وصولی: {coe}",
                 f"پله فعلی پاداش: {pct}",
                 "🔥 از این لحظه هر وصول می‌تواند جایگاه شما را تغییر دهد.",
                 "ضریب بالاتر = رتبه بهتر = پورسانت بیشتر"]
    elif kind == "daily":
        lines = [f"📊 گزارش روزانه {PLAN_NAME}", name, f"رتبه فعلی شما: {fa(rank)}",
                 f"ضریب وصولی: {coe}", f"پله فعلی پاداش: {pct}", *_distance_line(rank),
                 "🔥 هر وصول می‌تواند جایگاه شما را تغییر دهد.",
                 "ضریب بالاتر = رتبه بهتر = پورسانت بیشتر"]
    elif kind == "sc2":
        lines = head + ["🎉 تبریک، وارد محدوده پاداش شدید", f"رتبه فعلی: {fa(rank)}",
                        f"ضریب وصولی: {coe}", f"افزایش پورسانت فعلی: {pct}",
                        "🚀 حالا برای ورود به پله بالاتر رقابت کنید.", *_distance_line(rank)]
    elif kind == "sc3":
        lines = head + ["🚀 به پله بالاتر رسیدید", f"رتبه قبلی: {fa(prev_rank)}",
                        f"رتبه فعلی: {fa(rank)}",
                        f"افزایش پورسانت شما از {_pct(_increase(prev_rank))} به {pct} رسید.",
                        "🔥 ادامه دهید؛ پله بعدی نزدیک‌تر شده است."]
    elif kind == "sc4":
        lines = head + ["📈 رتبه شما بهتر شد", f"رتبه قبلی: {fa(prev_rank)}", f"رتبه فعلی: {fa(rank)}",
                        f"شما همچنان در پله {pct} قرار دارید.",
                        *_distance_line(rank, "فاصله تا پله بالاتر"),
                        "🔥 چند وصول مؤثر می‌تواند شما را وارد پله بعدی کند."]
    elif kind == "sc5":
        lines = head + ["🔄 جایگاه شما تغییر کرده است", f"رتبه قبلی: {fa(prev_rank)}",
                        f"رتبه فعلی: {fa(rank)}", f"پله پاداش شما همچنان {pct} است.",
                        "برای جلوگیری از افت بیشتر، روی استفاده مؤثر از شماره‌ها و افزایش وصول تمرکز کنید."]
    elif kind == "sc6":
        back = rank - TIERS[_tier_index(prev_rank)][0]
        lines = head + ["⚠️ پله پاداش شما تغییر کرد", f"رتبه قبلی: {fa(prev_rank)}",
                        f"رتبه فعلی: {fa(rank)}", f"افزایش پورسانت فعلی: {pct}",
                        f"فاصله تا برگشت به پله قبلی: {_ranks(back)}", "🔥 هنوز فرصت جبران دارید."]
    elif kind == "sc8":
        lines = head + ["🔥 وارد جمع ۲۰ نفر برتر شدید", f"رتبه فعلی: {fa(rank)}",
                        f"افزایش پورسانت: {pct}",
                        f"تنها {_ranks(rank - TIERS[0][0])} تا پله اول مسابقه فاصله دارید.",
                        "🏆 برای ورود به جمع ۳ نفر اول ادامه دهید."]
    elif kind == "sc9":
        lines = [f"🏆🔥 شما در جمع ۳ نفر اول ۵۰۴۰ هستید", f"👤 {name}", f"رتبه فعلی: {fa(rank)}",
                 f"ضریب وصولی: {coe}", f"🎁 افزایش پورسانت فعلی: {pct}",
                 "جایگاه صدر جدول تا پایان مسابقه متغیر است؛ برای حفظ رتبه پرقدرت ادامه دهید."]
    elif kind == "sc10":
        lines = ["👑 جایگاه شما در جمع ۳ نفر اول حفظ شد", f"👤 {name}", f"رتبه فعلی: {fa(rank)}",
                 f"ضریب وصولی: {coe}", f"افزایش پورسانت فعلی: {pct}",
                 "🔥 رقابت ادامه دارد؛ هر تغییر در ضریب می‌تواند رتبه را جابه‌جا کند."]
    elif kind == "sc11":
        boundary, next_inc = _next_tier(rank)
        lines = head + [f"🎯 فقط {_ranks(rank - boundary)} تا پله بعدی", f"رتبه فعلی شما: {fa(rank)}",
                        f"با ورود به رتبه {fa(boundary)}، افزایش پورسانت شما از {pct} به {_pct(next_inc)} می‌رسد.",
                        "🔥 این فاصله قابل جبران است."]
    elif kind == "sc12":
        lines = [f"⏳ روز پایانی {PLAN_NAME}", f"👤 {name}", f"رتبه فعلی شما: {fa(rank)}",
                 f"پله فعلی: {pct}", *_distance_line(rank, "فاصله تا پله بالاتر"),
                 "تا پایان امروز فرصت دارید جایگاه خود را تغییر دهید.",
                 "🔥 هر وصول می‌تواند تعیین‌کننده باشد."]
    elif kind == "sc13":
        lines = [f"🏁 {PLAN_NAME} به پایان رسید", f"👤 {name}", f"رتبه اولیه شما: {fa(rank)}",
                 f"افزایش پورسانت برآوردی: {pct}",
                 "این نتیجه بر اساس آخرین گزارش ثبت شده و تا تأیید نهایی اطلاعات، قطعی نیست.",
                 "نتیجه نهایی پس از کنترل و تأیید آمار اعلام خواهد شد."]
    else:
        raise ValueError(kind)
    return "\n".join(lines)


def _increase(rank):
    i = _tier_index(rank)
    return 0 if i is None else TIERS[i][1]


def classify(rank, prev_rank):
    """Most important change for someone now inside the top 500, or None."""
    top_last = TIERS[0][0]
    if rank <= top_last and (prev_rank is None or prev_rank > top_last):
        return "sc9"
    if prev_rank is None or prev_rank > REWARDED_COUNT:
        return "sc2"
    if rank <= 20 < prev_rank:
        return "sc8"
    now_tier, prev_tier = _tier_index(rank), _tier_index(prev_rank)
    if now_tier < prev_tier:
        return "sc3"
    if now_tier > prev_tier:
        return "sc6"
    if now_tier == 0:
        return None
    if prev_rank - rank >= _step(rank):
        return "sc11" if _near_next_tier(rank) else "sc4"
    if rank - prev_rank >= _step(rank):
        return "sc5"
    return None


# ---- render ------------------------------------------------------------------

def slot_kind(slot_jdt, prev):
    if slot_jdt > _req.CAMPAIGN_END:
        return "FINAL"
    if prev is None:
        return "FIRST"
    if slot_jdt.day == LAST_DAY and slot_jdt.hour == LAST_DAY_HOUR:
        return "LAST_DAY"
    if slot_jdt.hour == DAILY_HOUR:
        return "DAILY"
    return "CHANGES"


def render(report, reward_id, slot):
    table = report["table"]
    prev = _previous_ranks(report["slot_jdt"])
    kind = slot_kind(report["slot_jdt"], prev)
    top_last = TIERS[0][0]

    messages = []
    for _, r in table[table["rank"] <= REWARDED_COUNT].iterrows():
        name = r["کارشناس"]
        rank = int(r["rank"])
        prev_rank = None if prev is None else prev.get(name)
        if kind == "FINAL":
            scenario = "sc13"
        elif kind == "FIRST":
            scenario = "sc1"
        elif kind == "LAST_DAY":
            scenario = "sc12"
        elif kind == "DAILY":
            if rank <= top_last:
                scenario = "sc10" if prev_rank is not None and prev_rank <= top_last else "sc9"
            else:
                scenario = "daily"
        else:
            scenario = classify(rank, prev_rank)
            if scenario is None:
                continue
        messages.append(OutboundMessage(
            reward_id=reward_id, slot=slot, panel_user_id=name, chat_user_id="",
            contact=CONTACT_OVERRIDES.get(name, name), text=text_for(scenario, r, prev_rank),
        ))
    return messages
