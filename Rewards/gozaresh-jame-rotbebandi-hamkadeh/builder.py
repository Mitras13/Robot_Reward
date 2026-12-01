"""
gozaresh-jame-rotbebandi-hamkadeh/builder.py

Same ranking logic as the sibling gozaresh-jame-rotbebandi-5040/builder.py
(duplicated, not imported, per this project's per-reward isolation
convention) - pure ranking on paid_coe / paid / cartable_paid, zero-activity
کارشناسان dropped before ranking, ties share the same rank. The synthetic
"whole company" row (AAName == "همکده") is dropped before ranking or it
would win رتبه ۱ on paid/cartable_paid every time (it's the sum of everyone).
"""

import os

import pandas as pd

MONEY_TO_TOMAN = 1_000_000

_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")

_RAW_COLUMNS = ["AAName", "paid_coe", "paid", "cartable_paid"]

_COMPANY_TOTAL_ROW_NAME = "همکده"


def _rank_desc(series):
    """Rank 1 = highest value, ties share the same rank."""
    return series.rank(method="min", ascending=False).astype(int)


def build(raw_paths, slot_jdt):
    from Rewards import _invoices as inv

    from . import requirements as req

    df = inv.spk_like(raw_paths, "HK", *req.period_for_slot(slot_jdt))[_RAW_COLUMNS]
    df = df.rename(columns={"AAName": "کارشناس"})

    df["paid_coe"] = pd.to_numeric(df["paid_coe"], errors="coerce").fillna(0.0)
    df["paid"] = pd.to_numeric(df["paid"], errors="coerce").fillna(0.0) * MONEY_TO_TOMAN
    df["cartable_paid"] = pd.to_numeric(df["cartable_paid"], errors="coerce").fillna(0.0) * MONEY_TO_TOMAN

    df = df[df["کارشناس"].notna() & (df["کارشناس"].astype(str).str.strip() != "")]
    df = df[df["کارشناس"].astype(str).str.strip() != _COMPANY_TOTAL_ROW_NAME]
    df = df[(df["paid_coe"] != 0) | (df["paid"] != 0) | (df["cartable_paid"] != 0)].copy()

    df["رتبه ضریب وصولی"] = _rank_desc(df["paid_coe"])
    df["رتبه وصولی کل"] = _rank_desc(df["paid"])
    df["رتبه وصولی کارتابلی"] = _rank_desc(df["cartable_paid"])

    df = df.sort_values("رتبه ضریب وصولی").reset_index(drop=True)

    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    slot_label = slot_jdt.strftime("%Y_%m_%d_%H%M")
    df.to_csv(os.path.join(_OUTPUT_DIR, f"{slot_label}.csv"), index=False, encoding="utf-8-sig")

    period_start, period_end = req.period_for_slot(slot_jdt)
    return {
        "slot_jdt": slot_jdt,
        "period_start": period_start,
        "period_end": period_end,
        "table": df,
    }
