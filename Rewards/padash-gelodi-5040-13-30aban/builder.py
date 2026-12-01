"""Rank 5040 experts by collected cartable invoices containing Glodi."""

import os
import re

import pandas as pd

PRODUCT_CODES = {"9370998", "9370001"}
TIERS = [
    (1, 1, 1, 3_000_000),
    (2, 3, 2, 2_500_000),
    (4, 7, 3, 2_000_000),
    (8, 12, 4, 1_000_000),
    (13, 17, 5, 750_000),
    (18, 30, 6, 500_000),
    (31, 40, 7, 300_000),
]
PRIZED_COUNT = TIERS[-1][1]

_CODE_RE = re.compile(r"(\d+)\(\d+\)")
_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs", "_tables")
_TS_FMT = "%Y/%m/%d %H:%M:%S"


def tier_for_position(position):
    for first, last, tier, prize in TIERS:
        if first <= position <= last:
            return tier, prize
    return 0, 0


def _has_product(value):
    return bool(PRODUCT_CODES.intersection(_CODE_RE.findall(str(value))))


def _mode(series):
    values = series[series.str.strip() != ""]
    return values.mode().iloc[0] if not values.empty else ""


def _collection_time(df):
    kind = df["نوع پرداخت"].str.strip()
    result = df["تاریخ وضعیت مالی"].str.strip()
    result = result.mask(kind == "آنلاین", df["تاریخ پرداخت"].str.strip())
    return result.mask(kind == "کارت به کارت", df["تاریخ ثبت اطلاعات پرداختی"].str.strip())


def build(raw_paths, slot_jdt):
    from . import requirements as req

    start = req.CAMPAIGN_START.strftime(_TS_FMT)
    end = req.period_end_for_slot(slot_jdt).strftime(_TS_FMT)
    df = pd.read_csv(raw_paths["54.FCP"], encoding="utf-8-sig", dtype=str).fillna("")
    collected = _collection_time(df)
    df = df[
        (collected >= start) & (collected <= end)
        & (df["نوع ثبت فاکتور"].str.strip() == "کارتابلی")
        & (df["وضعیت مالی"].str.strip() == "تایید مالی")
        & (df["وضعیت فاکتور"].str.strip() != "لغو شده")
        & (df["فاکتور برگشتی"].str.strip() != "1")
        & (df["ثبت کننده"].str.strip() != "")
        & (~df["ثبت کننده"].str.contains("(تست)", regex=False))
        & df["کد محصولات"].map(_has_product)
    ].drop_duplicates("سریال فاکتور").copy()

    df["ثبت کننده"] = df["ثبت کننده"].str.strip()
    df["amount_toman"] = pd.to_numeric(df["مبلغ فاکتور"], errors="coerce").fillna(0) / 10
    table = (
        df.groupby("ثبت کننده", as_index=False)
        .agg(invoices=("سریال فاکتور", "nunique"), amount_toman=("amount_toman", "sum"),
             supervisor=("سوپروایزران سازنده فاکتور", _mode),
             sarparast=("سرپرست سازنده فاکتور", _mode))
        .rename(columns={"ثبت کننده": "کارشناس"})
        .sort_values(["invoices", "amount_toman", "کارشناس"], ascending=[False, False, True])
        .reset_index(drop=True)
    )
    table["position"] = table.index + 1
    tiers = table["position"].map(tier_for_position)
    table["tier"] = tiers.map(lambda value: value[0])
    table["prize_toman"] = tiers.map(lambda value: value[1])

    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    table.to_csv(os.path.join(_OUTPUT_DIR, f"{slot_jdt.strftime('%Y_%m_%d_%H%M')}.csv"),
                 index=False, encoding="utf-8-sig")
    return {
        "slot_jdt": slot_jdt,
        "period_start": req.CAMPAIGN_START,
        "period_end": req.period_end_for_slot(slot_jdt),
        "campaign_end": req.CAMPAIGN_END,
        "is_final": slot_jdt >= req.FINAL_SLOT,
        "table": table,
        "total_invoices": int(table["invoices"].sum()),
        "total_amount_toman": float(table["amount_toman"].sum()),
    }
