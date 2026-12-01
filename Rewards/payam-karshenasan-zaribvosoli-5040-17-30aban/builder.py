"""
payam-karshenasan-zaribvosoli-5040-17-30aban/builder.py  (copied unchanged from padash-zaribvosoli-5040-17-30aban/builder.py)

User 2026-11-08 (1405/08/17): same competition as
padash-zaribvosoli-hamkadeh-17-30aban, for 5040. Shared verbatim with
payam-karshenasan-zaribvosoli-5040-17-30aban/builder.py so the channel
reports and the personal messages always agree.

Entry floor: وصولی کارتابلی (cartable_paid) >= MIN_CARTABLE_MILLION (50
میلیون تومان) in the campaign window. Only people over the floor are ranked.

Ranking (qualified only) by ضریب وصولی (paid_coe from SP.54.SPK), rank 1 =
highest. Ties (user, same as همکده): higher وصولی کارتابلی wins, then وصولی
کل, then name.

Commission: base 15% (5040's base in the 2-16 آبان run - the plan text names
no base); the top REWARDED_COUNT (250) ranks get an increase:
  rank 1        +150% -> 37.5%
  rank 2-3      +100% -> 30%
  rank 4-10     +50%  -> 22.5%
  rank 11-25    +20%  -> 18%
  rank 26-50    +10%  -> 16.5%
  rank 51-100   +8%   -> 16.2%
  rank 101-160  +6%   -> 15.9%
  rank 161-250  +5%   -> 15.75%

درآمد اضافه برآوردی: وصولی کارتابلی (تومان) × (final - base)%.

Loading (copied from padash-zaribvosoli-5040-2-16aban): SP.54.SPK can have
several rows per AAName - they are summed; only names containing an English
letter (the agent suffix) are real کارشناسان.

The table keeps everyone with any activity; unqualified rows have rank =
NaN, increase 0. Units: SP.54.SPK's paid / cartable_paid are in میلیون تومان.

Writes the full table to outputs/{slot label}.csv - render.py reads the
previous one to detect rank changes.
"""

import math
import os
import re

import pandas as pd

BASE_COMMISSION_PCT = 15
REWARDED_COUNT = 250
MIN_CARTABLE_MILLION = 50

# (last rank inclusive, increase % over base commission), ascending by rank.
TIERS = [
    (1, 150),
    (3, 100),
    (10, 50),
    (25, 20),
    (50, 10),
    (100, 8),
    (160, 6),
    (250, 5),
]

_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")
_HAS_ENGLISH_LETTER = re.compile(r"[A-Za-z]")
_NUM_COLUMNS = ["paid_coe", "paid", "cartable_paid"]


def _supervisor(series):
    s = series.fillna("").astype(str).str.strip()
    s = s[s != ""]
    return s.mode().iloc[0] if not s.empty else ""


def has_rank(rank):
    return rank is not None and not (isinstance(rank, float) and math.isnan(rank))


def tier_index(rank):
    """Index into TIERS, or None for unranked / outside the top 250."""
    if not has_rank(rank):
        return None
    for i, (last_rank, _) in enumerate(TIERS):
        if rank <= last_rank:
            return i
    return None


def increase_pct_for_rank(rank):
    i = tier_index(rank)
    return 0 if i is None else TIERS[i][1]


def final_commission_pct(increase_pct):
    return round(BASE_COMMISSION_PCT * (1 + increase_pct / 100), 2)


def distance_to_next_tier(rank):
    """Ranks to climb to reach the next tier up; None at rank 1 or unranked.
    Outside the top 250 it is the distance to rank 250."""
    if not has_rank(rank):
        return None
    rank = int(rank)
    i = tier_index(rank)
    if i is None:
        return rank - REWARDED_COUNT
    if i == 0:
        return None
    return rank - TIERS[i - 1][0]


def extra_toman(cartable_paid_million, final_pct):
    return int(round(float(cartable_paid_million) * 1_000_000 * (float(final_pct) - BASE_COMMISSION_PCT) / 100))


def build(raw_paths, slot_jdt):
    from Rewards import _invoices as inv

    from . import requirements as req

    raw = inv.spk_like(raw_paths, "54", *req.period_for_slot(slot_jdt))
    if raw.empty:
        df = pd.DataFrame(columns=["کارشناس", "supervisor"] + _NUM_COLUMNS)
    else:
        raw = raw[raw["AAName"].notna()].copy()
        raw["AAName"] = raw["AAName"].astype(str).str.strip()
        raw = raw[raw["AAName"].map(lambda n: bool(_HAS_ENGLISH_LETTER.search(n)))].copy()
        for col in _NUM_COLUMNS:
            raw[col] = pd.to_numeric(raw[col], errors="coerce").fillna(0.0)
        df = (raw.groupby("AAName")
              .agg(supervisor=("supervisor__name", _supervisor), **{c: (c, "sum") for c in _NUM_COLUMNS})
              .reset_index().rename(columns={"AAName": "کارشناس"}))
    for col in _NUM_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df = df[(df["paid_coe"] > 0) | (df["paid"] > 0) | (df["cartable_paid"] > 0)].copy()
    df["qualified"] = df["cartable_paid"] >= MIN_CARTABLE_MILLION

    # qualified first, then the ranking order; unqualified by cartable_paid
    df = df.sort_values(
        ["qualified", "paid_coe", "cartable_paid", "paid", "کارشناس"],
        ascending=[False, False, False, False, True],
        kind="mergesort",
    ).reset_index(drop=True)
    n_qualified = int(df["qualified"].sum())
    unq = df.iloc[n_qualified:].sort_values(
        ["cartable_paid", "paid_coe", "کارشناس"], ascending=[False, False, True], kind="mergesort")
    df = pd.concat([df.iloc[:n_qualified], unq]).reset_index(drop=True)

    df["rank"] = [float(i + 1) if i < n_qualified else float("nan") for i in range(len(df))]
    df["increase_pct"] = df["rank"].apply(increase_pct_for_rank)
    df["final_commission_pct"] = df["increase_pct"].apply(final_commission_pct)
    df["extra_toman"] = [extra_toman(c, f) for c, f in zip(df["cartable_paid"], df["final_commission_pct"])]
    df["floor_gap_toman"] = [
        0 if q else int(round((MIN_CARTABLE_MILLION - float(c)) * 1_000_000))
        for q, c in zip(df["qualified"], df["cartable_paid"])
    ]

    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    slot_label = slot_jdt.strftime("%Y_%m_%d_%H%M")
    df.to_csv(os.path.join(_OUTPUT_DIR, f"{slot_label}.csv"), index=False, encoding="utf-8-sig")

    period_start, period_end = req.period_for_slot(slot_jdt)
    return {
        "slot_jdt": slot_jdt,
        "period_start": period_start,
        "period_end": period_end,
        "is_final": slot_jdt >= req.CAMPAIGN_END.replace(second=0),
        "table": df,
        "n_qualified": n_qualified,
    }
