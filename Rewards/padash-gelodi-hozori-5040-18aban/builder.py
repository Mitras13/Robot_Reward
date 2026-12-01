"""In-person 5040 experts whose cartable collection today beats the hall average.

Rules (user, 1405/08/18):
- who: SaleR label not دورکار, tagged همکف or منفی یک
  (Rewards/_invoices.in_person). No active/inactive filter - user
  1405/08/18: a seller deactivated mid-day must not drop out.
- money: 54.FCP invoices, financially approved, not cancelled / returned,
  «نوع ثبت فاکتور» == کارتابلی, COLLECTED today (fixed collection-time rule:
  online -> تاریخ پرداخت, card-to-card -> تاریخ ثبت اطلاعات پرداختی).
  Registration date does not matter.
- one shared average for both floors over in-person experts with at least
  one such collection today; strictly above the average wins one Glodi cream.

Every run also saves the full active in-person roster (floor / gender).
"""

import os

from Rewards import _invoices as inv

_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs", "_tables")


def build(raw_paths, slot_jdt):
    from . import requirements as req

    start, end = req.CAMPAIGN_START, req.period_end_for_slot(slot_jdt)
    sellers = inv.in_person(inv.load_sellers(raw_paths["54.SaleR_54"], "54"))
    roster = sellers[["seller", "floor", "gender", "seller_supervisor", "seller_sarparast"]].rename(
        columns={"seller": "کارشناس", "seller_supervisor": "supervisor", "seller_sarparast": "sarparast"})

    paid = inv.collected(inv.load_invoices(raw_paths["54.FCP"], "54"), start, end)
    paid = paid[paid["cartable"]]
    per = inv.per_seller(paid)[["seller", "cartable_invoices", "cartable_paid"]].rename(
        columns={"seller": "کارشناس", "cartable_invoices": "count", "cartable_paid": "amount_toman"})

    roster = roster.merge(per, on="کارشناس", how="left").fillna({"count": 0, "amount_toman": 0})
    roster["count"] = roster["count"].astype(int)

    sellers_today = roster[roster["amount_toman"] > 0]
    average = float(sellers_today["amount_toman"].mean()) if not sellers_today.empty else 0.0
    table = (
        sellers_today.assign(above=sellers_today["amount_toman"] > average)
        .sort_values(["amount_toman", "count", "کارشناس"], ascending=[False, False, True])
        .reset_index(drop=True)
    )
    table["position"] = table.index + 1
    winners = table[table["above"]].reset_index(drop=True)

    stamp = slot_jdt.strftime("%Y_%m_%d_%H%M")
    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    table.to_csv(os.path.join(_OUTPUT_DIR, f"{stamp}.csv"), index=False, encoding="utf-8-sig")
    roster.to_csv(os.path.join(_OUTPUT_DIR, f"roster_{stamp}.csv"), index=False, encoding="utf-8-sig")

    return {
        "slot_jdt": slot_jdt,
        "period_start": start,
        "period_end": end,
        "campaign_end": req.CAMPAIGN_END,
        "is_final": slot_jdt >= req.FINAL_SLOT,
        "average_toman": average,
        "roster": roster,
        "table": table,
        "winners": winners,
        "roster_count": len(roster),
        "roster_by_floor": roster["floor"].value_counts().to_dict(),
        "sellers_by_floor": table["floor"].value_counts().to_dict(),
        "sellers_count": len(table),
        "total_amount_toman": float(table["amount_toman"].sum()),
    }
