"""
payam-karshenasan-zaribvosoli-5040-2-16aban/builder.py  (copied unchanged from padash-zaribvosoli-5040-2-16aban/builder.py - same ranking, so the personal messages and the group reports always agree)

Same shape as padash-zaribvosoli-hamkadeh-2-16aban/builder.py (render.py
there was copied here), with 5040's data rules and tiers.

Eligibility (5040 rule, from padash-zaribvosoli-5040-18-30mehr): only a name
with at least one English letter (team suffix) is a real کارشناس; a name on
more than one row is summed. paid_coe == 0 -> not ranked.

Ranking: ضریب وصولی (paid_coe) desc; ties -> وصولی کل (paid), then وصولی
کارتابلی (cartable_paid), then name - unique ranks (user 2026-10-24, same
rule as the همکده run).

Commission (user 2026-10-24, announcement text): increase over the base:
  rank 1-3     +100%      rank 101-200  +8%
  rank 4-20    +50%       rank 201-300  +6%
  rank 21-50   +20%       rank 301-500  +5%
  rank 51-100  +10%       rank 501+     no increase
Base commission 15% - 5040's base in every earlier 5040 competition (the
announcement does not restate it).

Units: SP.54.SPK's paid / cartable_paid are in میلیون تومان.

Writes the full ranking to outputs/{slot label}.csv - render.py reads the
previous one to detect who newly entered the top 10.
"""

import os
import re

import pandas as pd

BASE_COMMISSION_PCT = 15
REWARDED_COUNT = 500

# (last rank inclusive, increase % over base commission), ascending by rank.
TIERS = [
    (3, 100),
    (20, 50),
    (50, 20),
    (100, 10),
    (200, 8),
    (300, 6),
    (500, 5),
]

_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")
_HAS_ENGLISH_LETTER = re.compile(r"[A-Za-z]")


def _supervisor(series):
    s = series.fillna("").astype(str).str.strip()
    s = s[s != ""]
    return s.mode().iloc[0] if not s.empty else ""


def increase_pct_for_rank(rank):
    for last_rank, increase_pct in TIERS:
        if rank <= last_rank:
            return increase_pct
    return 0


def final_commission_pct(increase_pct):
    return round(BASE_COMMISSION_PCT * (1 + increase_pct / 100), 2)


def build(raw_paths, slot_jdt):
    from . import requirements as req

    raw = pd.read_csv(raw_paths["SP.54.SPK"], encoding="utf-8-sig")
    cols = ["paid_coe", "paid", "cartable_paid"]
    if raw.empty:
        df = pd.DataFrame(columns=["کارشناس", "supervisor"] + cols)
    else:
        raw["AAName"] = raw["AAName"].astype(str).str.strip()
        raw = raw[raw["AAName"].map(lambda n: bool(_HAS_ENGLISH_LETTER.search(n)))].copy()
        for col in cols:
            raw[col] = pd.to_numeric(raw[col], errors="coerce").fillna(0.0)
        # supervisor shown next to each کارشناس (user 2026-10-27)
        df = (raw.groupby("AAName")
              .agg(supervisor=("supervisor__name", _supervisor), **{c: (c, "sum") for c in cols})
              .reset_index().rename(columns={"AAName": "کارشناس"}))
    df = df[df["paid_coe"] > 0].copy()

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
