import re

from Rewards import _invoices as inv

from .requirements import CAMPAIGN_START, period_end_for_slot

_SINGLE = re.compile(r"(?<!\d)(?:9370995|9370001)\((\d+)\)")
_DOUBLE = re.compile(r"(?<!\d)(?:9370994|9370998)\((\d+)\)")
_TIMESTAMP = "%Y/%m/%d %H:%M:%S"
SINGLE_PRIZE = 100_000
DOUBLE_PRIZE = 150_000


def qualifying_invoices(raw_paths, period_end):
    invoices = inv.load_invoices(raw_paths[inv.INVOICES["54"]], "54")
    registered = inv._ts(invoices["تاریخ ثبت"])
    in_window = registered.between(CAMPAIGN_START.strftime(_TIMESTAMP),
                                   period_end.strftime(_TIMESTAMP))
    eligible = inv.collected(invoices[in_window & invoices["cartable"]], CAMPAIGN_START, period_end)
    products = eligible["کد محصولات"]
    eligible["singles"] = products.map(
        lambda value: sum(int(quantity) for quantity in _SINGLE.findall(value))
    )
    # The export counts individual creams under the two-pack code (2, 4, 6, ...).
    eligible["doubles"] = products.map(
        lambda value: sum(int(quantity) // 2 for quantity in _DOUBLE.findall(value))
    )
    return eligible[(eligible["singles"] + eligible["doubles"]) > 0].copy()


def build(raw_paths, slot_jdt):
    period_end = period_end_for_slot(slot_jdt)
    invoices = qualifying_invoices(raw_paths, period_end)
    roster = inv.load_sellers(raw_paths[inv.SELLERS["54"]], "54")
    experts = inv.sales_experts(roster, "54")
    invoices = invoices[invoices["seller"].isin(experts["seller"])].copy()
    invoices["prize_toman"] = invoices["singles"] * SINGLE_PRIZE + invoices["doubles"] * DOUBLE_PRIZE
    table = invoices.groupby("seller", as_index=False).agg(
        supervisor=("supervisor", inv._mode),
        sarparast=("sarparast", inv._mode),
        invoices=("singles", "size"),
        singles=("singles", "sum"),
        doubles=("doubles", "sum"),
        prize_toman=("prize_toman", "sum"),
    ).sort_values(["prize_toman", "seller"], ascending=[False, True])
    sellers = set(table["seller"]) | set(experts.loc[experts["active"], "seller"])
    return {"slot_jdt": slot_jdt, "period_end": period_end, "table": table,
            "recipients": sorted(sellers)}
