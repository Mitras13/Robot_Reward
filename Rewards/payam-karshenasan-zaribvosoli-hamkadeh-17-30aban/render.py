"""
payam-karshenasan-zaribvosoli-hamkadeh-17-30aban/render.py

One personal text per کارشناس, from «سناریوی ربات همکده» (user 2026-11-08).
Recipients (user): only people inside the top REWARDED_COUNT (180), plus
whoever has just dropped out of it (scenario 7). Scenario 1 (still under the
30-million floor) is never sent.

CHANGES slots (12:10 / 15:10, 30 آبان 21:40) compare with this reward's own
previous slot table and send at most ONE message per person, the most
important state first:
  1. newly rank 1                         -> FIRST     (scenario 6)
  2. newly in the top 180                 -> ENTER     (scenario 2)
  3. moved up a tier                      -> TIER_UP   (scenario 3)
  4. moved down a tier (still in 180)     -> TIER_DOWN (scenario 5)
  5. same tier, rank improved, and now within NEAR ranks of the next tier
                                          -> NEAR      (scenario 4)
  6. was in the top 180, now outside      -> EXIT      (scenario 7)
  otherwise nothing.
  NEAR: rank 1-15 -> 2, 16-60 -> 5, 61+ -> 10.

DAILY (18:40, and the very first run): full status to everyone in the top
180 - rank 1 gets scenario 6, the rest the scenario-2 fields.
FINAL (1 آذر 00:10): the same fields as «نتیجه نهایی اولیه».

Every message ends with the scenario's DISCLAIMER. Amount = درآمد اضافه
برآوردی = وصولی کارتابلی × (final - base)% (builder.extra_toman).

contact = AAName (+ CONTACT_OVERRIDES from the earlier همکده runs), sent by
the active sender.
"""

import os
import re

import pandas as pd

from Senders.message import OutboundMessage

from . import builder as _builder
from . import requirements as _req
from .builder import REWARDED_COUNT, TIERS, distance_to_next_tier, has_rank, tier_index

PLAN_NAME = "رقابت ویژه ضریب وصولی کارشناسان همکده"
END_TEXT = "۳۰ آبان"
DAILY_HOUR = 18
DISCLAIMER = "رتبه و مبلغ پاداش برآوردی است و تا پایان مسابقه با تغییر ضریب وصولی می‌تواند تغییر کند."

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


def _toman(million):
    return f"{_int(float(million) * 1_000_000)} تومان"


def _when(jdt):
    return f"{fa(jdt.day)} {MONTH_NAMES[jdt.month]} ساعت {fa(jdt.strftime('%H:%M'))}"


def _near(rank):
    return 2 if rank <= 15 else 5 if rank <= 60 else 10


# ---- previous slot ---------------------------------------------------------

def _previous_ranks(slot_jdt):
    """{name: rank or None} from this reward's latest slot table strictly
    before this slot, or None on the first run."""
    out_dir = _builder._OUTPUT_DIR
    current = f"{slot_jdt.strftime('%Y_%m_%d_%H%M')}.csv"
    try:
        names = sorted(f for f in os.listdir(out_dir) if _SLOT_CSV_RE.match(f) and f < current)
    except OSError:
        return None
    if not names:
        return None
    prev = pd.read_csv(os.path.join(out_dir, names[-1]), encoding="utf-8-sig")
    return {str(row["کارشناس"]).strip(): (int(row["rank"]) if has_rank(row["rank"]) else None)
            for _, row in prev.iterrows()}


def _in_reward(rank):
    return rank is not None and rank <= REWARDED_COUNT


# ---- texts -------------------------------------------------------------------

def _wrap(name, body):
    return "\n".join([f"🏆 {PLAN_NAME}", f"👤 {name}", "", *body, "", f"📌 {DISCLAIMER}"])


def _first_body(r, final=False):
    lines = [
        "👑🏆 شما نفر اول رقابت همکده هستید" if not final else "👑🏆 شما رقابت را در جایگاه نفر اول به پایان رساندید",
        f"ضریب وصولی: {_int(r['paid_coe'])}",
        f"افزایش پورسانت فعلی: {_pct(r['increase_pct'])}",
        f"پورسانت نهایی: {_pct(r['final_commission_pct'])}",
        f"💰 درآمد اضافه برآوردی: {_int(r['extra_toman'])} تومان",
    ]
    if not final:
        lines.append(f"جایگاه اول تا پایان {END_TEXT} متغیر است.")
    return lines


def _status_fields(r):
    return [
        f"رتبه فعلی: {fa(int(r['rank']))}",
        f"ضریب وصولی: {_int(r['paid_coe'])}",
        f"وصولی کارتابلی: {_toman(r['cartable_paid'])}",
        f"افزایش پورسانت فعلی: {_pct(r['increase_pct'])}",
        f"💰 درآمد اضافه برآوردی: {_int(r['extra_toman'])} تومان",
    ]


def daily_text(r, report, final=False):
    rank = int(r["rank"])
    if final:
        head = [f"🏁 نتیجه نهایی اولیه - گزارش تا پایان {END_TEXT}"]
    else:
        head = [f"📊 وضعیت شما در رقابت - داده‌ها تا {_when(report['period_end'])}"]
    if rank == 1:
        body = head + [""] + _first_body(r, final)
    else:
        body = head + [""] + _status_fields(r)
        if final:
            body.append("این نتیجه تا تأیید نهایی اطلاعات قطعی نیست و پس از کنترل آمار اعلام خواهد شد.")
        else:
            d = distance_to_next_tier(rank)
            nxt = TIERS[tier_index(rank) - 1]
            body.append(f"🎯 فاصله تا پله بعدی ({_pct(nxt[1])} افزایش پورسانت): {fa(d)} رتبه")
            body.append("رتبه شما تا پایان مسابقه متغیر است.")
    return _wrap(r["کارشناس"], body)


def event_text(kind, r, prev_rank):
    name = r["کارشناس"]
    rank = int(r["rank"]) if has_rank(r["rank"]) else None
    if kind == "FIRST":
        return _wrap(name, _first_body(r))
    if kind == "ENTER":
        return _wrap(name, ["🎉 وارد رقابت پاداش همکده شدید", *_status_fields(r),
                            "رتبه شما تا پایان مسابقه متغیر است."])
    if kind == "TIER_UP":
        prev_inc = TIERS[tier_index(prev_rank)][1]
        return _wrap(name, [
            "🚀 به پله بالاتر رسیدید",
            f"رتبه قبلی: {fa(prev_rank)}",
            f"رتبه فعلی: {fa(rank)}",
            f"افزایش پورسانت شما از {_pct(prev_inc)} به {_pct(r['increase_pct'])} رسید.",
            f"💰 درآمد اضافه برآوردی فعلی: {_int(r['extra_toman'])} تومان",
        ])
    if kind == "NEAR":
        i = tier_index(rank)
        border, next_inc = TIERS[i - 1]
        return _wrap(name, [
            f"🎯 فقط {fa(rank - border)} رتبه تا پله بعدی فاصله دارید",
            f"رتبه فعلی: {fa(rank)}",
            f"با رسیدن به رتبه {fa(border)}، افزایش پورسانت شما به {_pct(next_inc)} خواهد رسید.",
        ])
    if kind == "TIER_DOWN":
        back = rank - TIERS[tier_index(prev_rank)][0]
        return _wrap(name, [
            "🔄 جایگاه شما تغییر کرده است",
            f"رتبه فعلی: {fa(rank)}",
            f"افزایش پورسانت فعلی: {_pct(r['increase_pct'])}",
            f"فاصله تا برگشت به پله قبلی: {fa(back)} رتبه",
            "هنوز تا پایان مسابقه فرصت جبران دارید.",
        ])
    if kind == "EXIT":
        return _wrap(name, [
            "🔄 در گزارش فعلی از محدوده پاداش خارج شده‌اید",
            f"رتبه فعلی: {fa(rank)}",
            f"فاصله تا ورود مجدد به جمع {fa(REWARDED_COUNT)} نفر: {fa(rank - REWARDED_COUNT)} رتبه",
            "هنوز فرصت بازگشت به جدول وجود دارد.",
        ])
    raise ValueError(kind)


def classify(rank, prev_rank):
    """Most important change since the previous slot, or None."""
    if not _in_reward(rank):
        # EXIT only with a real rank (a drop under the floor has no rank to show)
        if _in_reward(prev_rank) and rank is not None:
            return "EXIT"
        return None
    if rank == 1 and prev_rank != 1:
        return "FIRST"
    if not _in_reward(prev_rank):
        return "ENTER"
    now_tier, prev_tier = tier_index(rank), tier_index(prev_rank)
    if now_tier < prev_tier:
        return "TIER_UP"
    if now_tier > prev_tier:
        return "TIER_DOWN"
    if now_tier > 0 and rank < prev_rank and distance_to_next_tier(rank) <= _near(rank):
        return "NEAR"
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
    for _, r in table.iterrows():
        name = r["کارشناس"]
        rank = int(r["rank"]) if has_rank(r["rank"]) else None
        if kind in ("FINAL", "DAILY"):
            if not _in_reward(rank):
                continue
            text = daily_text(r, report, final=(kind == "FINAL"))
        else:
            prev_rank = prev.get(name)
            event = classify(rank, prev_rank)
            if event is None:
                continue
            text = event_text(event, r, prev_rank)
        messages.append(OutboundMessage(
            reward_id=reward_id, slot=slot, panel_user_id=name, chat_user_id="",
            contact=CONTACT_OVERRIDES.get(name, name), text=text,
        ))
    return messages
