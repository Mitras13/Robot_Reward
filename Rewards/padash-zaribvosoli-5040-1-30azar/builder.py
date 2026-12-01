"""Rank 5040 sellers by collection coefficient and calculate commission increases."""

import math
import os
import re

import pandas as pd

BASE_COMMISSION_PCT = 15
REWARDED_COUNT = 400
MIN_CARTABLE_MILLION = 100
TIERS = [
    (1, 300),
    (3, 200),
    (10, 100),
    (25, 50),
    (50, 25),
    (100, 15),
    (200, 10),
    (300, 6),
    (400, 5),
]

_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")
_HAS_ENGLISH_LETTER = re.compile(r"[A-Za-z]")
_NUM_COLUMNS = ["paid_coe", "paid", "cartable_paid"]
_NOT_EXPERT_NAMES = {"سایت", "سایت همکده", "همکده"}


def _is_expert_name(name):
    value = str(name).strip()
    return bool(value) and not value.startswith("سایت") and value not in _NOT_EXPERT_NAMES


def _supervisor(series):
    values = series.fillna("").astype(str).str.strip()
    values = values[values != ""]
    return values.mode().iloc[0] if not values.empty else ""


def has_rank(rank):
    return rank is not None and not (isinstance(rank, float) and math.isnan(rank))


def tier_index(rank):
    if not has_rank(rank) or rank > REWARDED_COUNT:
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
    if not has_rank(rank):
        return None
    rank = int(rank)
    i = tier_index(rank)
    if i is None:
        return max(0, rank - REWARDED_COUNT)
    if i == 0:
        return None
    return rank - TIERS[i - 1][0]


def extra_toman(paid_million, final_pct):
    return int(round(float(paid_million) * 1_000_000 * (float(final_pct) - BASE_COMMISSION_PCT) / 100))


def build(raw_paths, slot_jdt):
    from Rewards import _invoices as inv

    from . import requirements as req

    raw = inv.spk_like(raw_paths, "54", *req.period_for_slot(slot_jdt))
    if raw.empty:
        df = pd.DataFrame(columns=["کارشناس", "supervisor"] + _NUM_COLUMNS)
    else:
        raw = raw[raw["AAName"].notna()].copy()
        raw["AAName"] = raw["AAName"].astype(str).str.strip()
        raw = raw[raw["AAName"].map(
            lambda name: _is_expert_name(name)
            and bool(_HAS_ENGLISH_LETTER.search(str(name)))
        )].copy()
        for col in _NUM_COLUMNS:
            raw[col] = pd.to_numeric(raw[col], errors="coerce").fillna(0.0)
        df = (
            raw.groupby("AAName")
            .agg(supervisor=("supervisor__name", _supervisor),
                 **{col: (col, "sum") for col in _NUM_COLUMNS})
            .reset_index()
            .rename(columns={"AAName": "کارشناس"})
        )

    for col in _NUM_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df = df[(df["paid_coe"] > 0) | (df["paid"] > 0) | (df["cartable_paid"] > 0)].copy()
    df["qualified"] = (df["cartable_paid"] >= MIN_CARTABLE_MILLION) & (df["paid_coe"] > 0)

    qualified = df[df["qualified"]].sort_values(
        ["paid_coe", "cartable_paid", "paid", "کارشناس"],
        ascending=[False, False, False, True],
        kind="mergesort",
    )
    unqualified = df[~df["qualified"]].sort_values(
        ["cartable_paid", "paid_coe", "کارشناس"],
        ascending=[False, False, True],
        kind="mergesort",
    )
    df = pd.concat([qualified, unqualified], ignore_index=True)
    n_qualified = len(qualified)
    df["rank"] = [float(i + 1) if i < n_qualified else float("nan") for i in range(len(df))]
    df["increase_pct"] = df["rank"].apply(increase_pct_for_rank)
    df["final_commission_pct"] = df["increase_pct"].apply(final_commission_pct)
    df["extra_toman"] = [
        extra_toman(paid, final) if has_rank(rank) and rank <= REWARDED_COUNT else 0
        for paid, final, rank in zip(df["paid"], df["final_commission_pct"], df["rank"])
    ]
    df["floor_gap_toman"] = [
        0 if qualified else int(round(max(0, MIN_CARTABLE_MILLION - float(cartable)) * 1_000_000))
        for qualified, cartable in zip(df["qualified"], df["cartable_paid"])
    ]

    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    df.to_csv(os.path.join(_OUTPUT_DIR, f"{slot_jdt.strftime('%Y_%m_%d_%H%M')}.csv"),
              index=False, encoding="utf-8-sig")

    period_start, period_end = req.period_for_slot(slot_jdt)
    return {
        "slot_jdt": slot_jdt,
        "period_start": period_start,
        "period_end": period_end,
        "is_final": slot_jdt >= req.CAMPAIGN_END.replace(second=0),
        "table": df,
        "n_qualified": n_qualified,
    }
