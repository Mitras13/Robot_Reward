"""
payam-karshenasan-zaribvosoli-hamkadeh-2-16aban/builder.py  (copied unchanged from padash-zaribvosoli-hamkadeh-2-16aban/builder.py - same ranking, so the personal messages and the group reports always agree)

Ranking + tiers copied unchanged from padash-zaribvosoli-hamkadeh-11-25mehr
(user 2026-10-24: same competition repeated).

Ranks every active کارشناس by ضریب وصولی (paid_coe from SP.HK.SPK,
cumulative from campaign start through this slot). Rank 1 = highest. Ranks
are always unique - ties broken by وصولی کل (paid), then وصولی کارتابلی
(cartable_paid), then name (only to keep the order deterministic).

Commission: base 20%; the top REWARDED_COUNT ranks get an increase on top:
  rank 1-2      +150% -> 50%
  rank 3-10     +100% -> 40%
  rank 11-20    +50%  -> 30%
  rank 21-40    +20%  -> 24%
  rank 41-80    +10%  -> 22%
  rank 81-130   +8%   -> 21.6%
  rank 131-180  +6%   -> 21.2%
  rank 181-250  +5%   -> 21%
  rank 251+     no increase (base 20%)

Dropped before ranking: blank names, the aggregate company row ("همکده"),
and anyone with paid_coe == 0 (no collection at all this period).

Units: SP.HK.SPK's paid / cartable_paid are in میلیون تومان.

Writes the full ranking to outputs/{slot label}.csv - render.py reads the
previous one to detect who newly entered the top 10.
"""

import os

import pandas as pd

BASE_COMMISSION_PCT = 20
REWARDED_COUNT = 250

# (last rank inclusive, increase % over base commission), ascending by rank.
TIERS = [
    (2, 150),
    (10, 100),
    (20, 50),
    (40, 20),
    (80, 10),
    (130, 8),
    (180, 6),
    (250, 5),
]

_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")
# supervisor__name: shown next to each کارشناس (user 2026-10-27)
_RAW_COLUMNS = ["AAName", "supervisor__name", "paid_coe", "paid", "cartable_paid"]
_COMPANY_TOTAL_ROW_NAME = "همکده"


def increase_pct_for_rank(rank):
    for last_rank, increase_pct in TIERS:
        if rank <= last_rank:
            return increase_pct
    return 0


def final_commission_pct(increase_pct):
    return round(BASE_COMMISSION_PCT * (1 + increase_pct / 100), 2)


def build(raw_paths, slot_jdt):
    from . import requirements as req

    df = pd.read_csv(raw_paths["SP.HK.SPK"], encoding="utf-8-sig", usecols=_RAW_COLUMNS)
    df = df.rename(columns={"AAName": "کارشناس", "supervisor__name": "supervisor"})
    for col in ("paid_coe", "paid", "cartable_paid"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    names = df["کارشناس"].astype(str).str.strip()
    df = df[df["کارشناس"].notna() & (names != "") & (names != _COMPANY_TOTAL_ROW_NAME)]
    df = df[df["paid_coe"] > 0].copy()
    df["کارشناس"] = df["کارشناس"].astype(str).str.strip()
    df["supervisor"] = df["supervisor"].fillna("").astype(str).str.strip()

    df = df.sort_values(
        ["paid_coe", "paid", "cartable_paid", "کارشناس"],
        ascending=[False, False, False, True],
        kind="mergesort",
    ).reset_index(drop=True)
    df["rank"] = range(1, len(df) + 1)
    df["increase_pct"] = df["rank"].apply(increase_pct_for_rank)
    df["final_commission_pct"] = df["increase_pct"].apply(final_commission_pct)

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
    }
