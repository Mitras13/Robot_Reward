"""Copper-peptide tonic reward, 5040, 1405/08/19 (user 1405/08/19).

Qualifying invoice (54.FCP, Rewards/_invoices.load_invoices):
- valid: financially approved, not cancelled / returned, not a test seller
- «نوع ثبت فاکتور» == کارتابلی
- registered («تاریخ ثبت») AND collected (fixed collection-time rule) on
  19 Aban, up to the slot
- contains a copper-peptide tonic pack (user 1405/08/19): code 9380996 =
  the two-unit product («... پپتید مس 2», shows as '9380996(2)' in
  «کد محصولات»), code 9380997 = the three-unit product ('9380997(3)').
  The bracket is the unit count, so packs = units // pack size. Other
  products on the same invoice don't matter.

Prize per invoice = 100,000 toman per two-unit pack + 150,000 per
three-unit pack (user 1405/08/19; e.g. 4 units of 9380996 = 2 x 100k).
Every 5040 expert counts - in-person and remote, every league.
"""

import os
import re

import pandas as pd

from Rewards import _invoices as inv

PRODUCT_NAME = "تونیک ضدریزش پپتید مس"
# code -> (column, units per pack, prize per pack in toman)
PACKS = {"9380996": ("two", 2, 100_000), "9380997": ("three", 3, 150_000)}

_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs", "_tables")
_TS_FMT = "%Y/%m/%d %H:%M:%S"


_CODE_RE = re.compile(r"(\d+)\((\d+)\)")


def packs_of(codes):
    """«کد محصولات» -> {"two": n, "three": n, "units": n}."""
    out = {"two": 0, "three": 0, "units": 0}
    for code, units in _CODE_RE.findall(str(codes)):
        if code in PACKS:
            col, size, _ = PACKS[code]
            out[col] += int(units) // size
            out["units"] += int(units)
    return out


def prize_for(packs):
    return sum(packs[col] * prize for col, _, prize in PACKS.values())


def compute(raw_paths, slot_jdt):
    """The full report, without writing anything to disk."""
    from . import requirements as req

    start, end = req.CAMPAIGN_START, req.period_end_for_slot(slot_jdt)
    df = inv.collected(inv.load_invoices(raw_paths["54.FCP"], "54"), start, end)
    registered = inv._ts(df["تاریخ ثبت"])
    df = df[df["cartable"]
            & (registered >= start.strftime(_TS_FMT)) & (registered <= end.strftime(_TS_FMT))].copy()
    packs = df["کد محصولات"].map(packs_of)
    for col in ("two", "three", "units"):
        df[col] = packs.map(lambda p, c=col: p[c]).astype(int)
    df["prize_toman"] = packs.map(prize_for).astype(int)
    df = df[df["prize_toman"] > 0].copy()
    df["registered_at"] = registered.reindex(df.index)

    invoices = df[["سریال فاکتور", "seller", "supervisor", "sarparast", "two", "three", "units", "amount_toman",
                   "registered_at", "collected_at", "نوع پرداخت", "prize_toman"]].rename(
        columns={"سریال فاکتور": "serial", "seller": "کارشناس", "نوع پرداخت": "payment"})
    invoices = invoices.sort_values(["collected_at", "serial"]).reset_index(drop=True)

    if invoices.empty:
        table = pd.DataFrame(columns=["کارشناس", "supervisor", "sarparast", "two", "three",
                                      "invoices", "units", "amount_toman", "prize_toman", "position"])
    else:
        table = (
            invoices.groupby("کارشناس", as_index=False)
            .agg(supervisor=("supervisor", inv._mode), sarparast=("sarparast", inv._mode),
                 two=("two", "sum"), three=("three", "sum"),
                 invoices=("serial", "nunique"), units=("units", "sum"),
                 amount_toman=("amount_toman", "sum"), prize_toman=("prize_toman", "sum"))
            .sort_values(["prize_toman", "invoices", "کارشناس"], ascending=[False, False, True])
            .reset_index(drop=True)
        )
        for col in ("two", "three", "invoices", "units", "prize_toman"):
            table[col] = table[col].astype(int)
        table["position"] = table.index + 1

    return {
        "slot_jdt": slot_jdt,
        "period_start": start,
        "period_end": end,
        "campaign_end": req.CAMPAIGN_END,
        "is_final": slot_jdt >= req.FINAL_SLOT,
        "table": table,
        "invoices": invoices,
        "experts_count": len(table),
        "invoices_count": len(invoices),
        "two_count": int(table["two"].sum()) if len(table) else 0,
        "three_count": int(table["three"].sum()) if len(table) else 0,
        "units_count": int(invoices["units"].sum()) if len(invoices) else 0,
        "total_prize_toman": int(invoices["prize_toman"].sum()) if len(invoices) else 0,
    }


def build(raw_paths, slot_jdt):
    report = compute(raw_paths, slot_jdt)
    stamp = slot_jdt.strftime("%Y_%m_%d_%H%M")
    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    report["table"].to_csv(os.path.join(_OUTPUT_DIR, f"{stamp}.csv"), index=False, encoding="utf-8-sig")
    report["invoices"].to_csv(os.path.join(_OUTPUT_DIR, f"invoices_{stamp}.csv"), index=False,
                              encoding="utf-8-sig")
    return report
