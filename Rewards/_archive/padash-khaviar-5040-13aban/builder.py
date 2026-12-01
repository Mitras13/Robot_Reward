"""Per sold pack: single quantity; double quantity / 2. Gifts excluded."""
import os
import re

import pandas as pd

SINGLE_CODE = "9350994"
DOUBLE_CODE = "9350993"
SINGLE_PRIZE_TOMAN = 100_000
DOUBLE_PRIZE_TOMAN = 150_000

_OWNER_COL = "ثبت کننده"
_REG_COL = "تاریخ ثبت"
_PAY_COL = "تاریخ وضعیت مالی"
_CODES_COL = "کد محصولات"

_CODE_RE = re.compile(r"(\d+)\((\d+)\)")

_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs")

_TS_FMT = "%Y/%m/%d %H:%M:%S"


def _code_qty(codes_text, code):
    return sum(int(q) for c, q in _CODE_RE.findall(str(codes_text)) if c == code)


def build(raw_paths, slot_jdt):
    from . import requirements as req

    start = req.CAMPAIGN_START.strftime(_TS_FMT)
    end = req.CAMPAIGN_END.strftime(_TS_FMT)
    pay_end = req.period_end_for_slot(slot_jdt).strftime(_TS_FMT)

    df = pd.read_csv(raw_paths["54.FCR"], encoding="utf-8-sig", dtype=str).fillna("")
    reg = df[_REG_COL].str.strip()
    kind = df["نوع پرداخت"].str.strip()
    pay = df[_PAY_COL].str.strip()
    pay = pay.mask(kind == "آنلاین", df["تاریخ پرداخت"].str.strip())
    pay = pay.mask(kind == "کارت به کارت", df["تاریخ ثبت اطلاعات پرداختی"].str.strip())
    df = df[
        (reg >= start) & (reg <= pay_end)
        & (pay >= start) & (pay <= pay_end)
        & (df["نوع ثبت فاکتور"].str.strip() == "کارتابلی")
        & (df["وضعیت مالی"].str.strip() == "تایید مالی")
        & (df["وضعیت فاکتور"].str.strip() != "لغو شده")
        & (df["فاکتور برگشتی"].str.strip() != "1")
        & (df[_OWNER_COL].str.strip() != "")
        & (~df[_OWNER_COL].str.contains("(تست)", regex=False))
    ].drop_duplicates("سریال فاکتور").copy()

    df["single_packs"] = df[_CODES_COL].map(lambda t: _code_qty(t, SINGLE_CODE))
    df["double_packs"] = df[_CODES_COL].map(lambda t: _code_qty(t, DOUBLE_CODE) // 2)
    df = df[(df["single_packs"] > 0) | (df["double_packs"] > 0)]

    table = (
        df.groupby(_OWNER_COL, as_index=False)
        .agg(single_packs=("single_packs", "sum"), double_packs=("double_packs", "sum"),
             invoices=("سریال فاکتور", "nunique"))
        .rename(columns={_OWNER_COL: "کارشناس"})
    )
    table["prize_toman"] = (table["single_packs"] * SINGLE_PRIZE_TOMAN
                            + table["double_packs"] * DOUBLE_PRIZE_TOMAN)
    table = table.sort_values(["prize_toman", "کارشناس"], ascending=[False, True]).reset_index(drop=True)

    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    table.to_csv(os.path.join(_OUTPUT_DIR, f"{slot_jdt.strftime('%Y_%m_%d_%H%M')}.csv"),
                 index=False, encoding="utf-8-sig")

    return {
        "slot_jdt": slot_jdt,
        "is_final": req.is_final_slot(slot_jdt),
        "table": table,
        "period_end": req.period_end_for_slot(slot_jdt),
    }
