"""
payam-karshenasan-zaribvosoli-hamkadeh-17-30aban/builder.py  (copied unchanged from padash-zaribvosoli-hamkadeh-17-30aban/builder.py - same ranking, so the personal messages and the channel reports always agree)

User 2026-11-08 (1405/08/17). Shared verbatim with
payam-karshenasan-zaribvosoli-hamkadeh-17-30aban/builder.py so the channel
reports and the personal messages always agree.

Entry floor: وصولی کارتابلی (cartable_paid) >= MIN_CARTABLE_MILLION (30
میلیون تومان) in the campaign window. Only people over the floor are ranked.

Ranking (qualified only) by ضریب وصولی (paid_coe from SP.HK.SPK - the panel's
ضریب وصولی کارتابلی), rank 1 = highest. Ties (user): higher وصولی کارتابلی
wins, then وصولی کل, then name (only to keep the order deterministic).

Commission: base 20%; the top REWARDED_COUNT (180) ranks get an increase:
  rank 1        +200% -> 60%
  rank 2        +150% -> 50%
  rank 3-5      +100% -> 40%
  rank 6-15     +50%  -> 30%
  rank 16-30    +20%  -> 24%
  rank 31-60    +10%  -> 22%
  rank 61-110   +8%   -> 21.6%
  rank 111-150  +6%   -> 21.2%
  rank 151-180  +5%   -> 21%

درآمد اضافه برآوردی (user): وصولی کارتابلی (تومان) × (final - base)%.

The table keeps everyone with any activity (so the full report can show
«وضعیت عبور از کف»); unqualified rows have rank = NaN, increase 0.
Dropped: blank names, the aggregate company row ("همکده"), and rows with
no paid_coe, no paid and no cartable_paid at all.

Units: SP.HK.SPK's paid / cartable_paid are in میلیون تومان.

Writes the full table to outputs/{slot label}.csv - render.py reads the
previous one to detect rank changes.
"""

import math
import os

import pandas as pd

BASE_COMMISSION_PCT = 20
REWARDED_COUNT = 180
MIN_CARTABLE_MILLION = 30

# (last rank inclusive, increase % over base commission), ascending by rank.
TIERS = [
    (1, 200),
    (2, 150),
    (5, 100),
    (15, 50),
    (30, 20),
    (60, 10),
    (110, 8),
    (150, 6),
    (180, 5),
]

_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")
_RAW_COLUMNS = ["AAName", "supervisor__name", "paid_coe", "paid", "cartable_paid"]
_NOT_EXPERT_NAMES = {"سایت", "سایت همکده", "همکده"}


def _is_expert_name(name):
    value = str(name).strip()
    return bool(value) and value not in _NOT_EXPERT_NAMES


def has_rank(rank):
    return rank is not None and not (isinstance(rank, float) and math.isnan(rank))


def tier_index(rank):
    """Index into TIERS, or None for unranked / outside the top 180."""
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
    Outside the top 180 it is the distance to rank 180."""
    if not has_rank(rank):
        return None
    rank = int(rank)
    i = tier_index(rank)
    if i is None:
        return rank - REWARDED_COUNT
    if i == 0:
        return None
    return rank - TIERS[i - 1][0]


def extra_toman(paid_million, final_pct):
    return int(round(float(paid_million) * 1_000_000 * (float(final_pct) - BASE_COMMISSION_PCT) / 100))


def build(raw_paths, slot_jdt):
    from Rewards import _invoices as inv

    from . import requirements as req

    df = inv.spk_like(raw_paths, "HK", *req.period_for_slot(slot_jdt))[_RAW_COLUMNS]
    df = df.rename(columns={"AAName": "کارشناس", "supervisor__name": "supervisor"})
    for col in ("paid_coe", "paid", "cartable_paid"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    df = df[df["کارشناس"].map(_is_expert_name)]
    df = df[(df["paid_coe"] > 0) | (df["paid"] > 0) | (df["cartable_paid"] > 0)].copy()
    df["کارشناس"] = df["کارشناس"].astype(str).str.strip()
    df["supervisor"] = df["supervisor"].fillna("").astype(str).str.strip()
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
    df["extra_toman"] = [extra_toman(paid, f) for paid, f in zip(df["paid"], df["final_commission_pct"])]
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
