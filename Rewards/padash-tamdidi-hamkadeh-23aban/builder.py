"""Renewal-invoice reward, Hamkadeh, 1405/08/23 17:30 -> 21:00 (user 1405/08/24).

Qualifying invoice (HK.INV_SAL_HK, Rewards/_invoices.load_invoices):
- valid: financially approved, not cancelled / returned, not a test seller
- registered AND collected inside the window (fixed collection-time rule)
- تمدیدی: «آخرین مشاوره» filled in AND no HK.EXT entry for the same number
  («شماره مشتری» == EXT «موبایل») in the LOOKBACK_DAYS before collection;
  EXT rows of the agencies in EXCLUDED_AGENCIES never count as an ad
- cartable and manual both count
- contains at least one of the package courses below («نام پکیج به همراه
  تعداد», e.g. 'دوره آغازین (2 جلسه با تخفیف 24%) با تعداد - 1')

Prize = fixed prize per package x its count. Commission (20% of the package
price) is only shown next to it, as «جمع درآمد» = commission + prize.
"""

import os
import re

import jdatetime
import pandas as pd

from Rewards import _invoices as inv

EXCLUDED_AGENCIES = ["wordpress", "tamdid", "سایت همکده"]
COMMISSION_PCT = 20
NOT_EXPERTS = {"سایت"}

# (package name, price toman, prize toman) - user 1405/08/24
PACKAGES = [
    ("آغازین", 3_420_000, 150_000),
    ("گام نخست", 5_130_000, 250_000),
    ("همراه", 6_840_000, 400_000),
    ("پیوستگی", 8_550_000, 600_000),
    ("تداوم", 11_970_000, 1_000_000),
    ("امتداد", 15_390_000, 1_500_000),
    ("حامی", 18_810_000, 2_100_000),
    ("مسیر هموار", 22_230_000, 2_900_000),
    ("افق روشن", 25_650_000, 3_800_000),
]
PRICE = {name: price for name, price, _ in PACKAGES}
PRIZE = {name: prize for name, _, prize in PACKAGES}
_PACK_RE = {name: re.compile(r"دوره\s*" + r"\s*".join(name.split()) + r"[^,]*?با تعداد\s*-\s*(\d+)")
            for name, _, _ in PACKAGES}

_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs", "_tables")
_TS_FMT = "%Y/%m/%d %H:%M:%S"


def commission(name):
    return PRICE[name] * COMMISSION_PCT // 100


def packs_of(text):
    """«نام پکیج به همراه تعداد» -> {package name: count}."""
    out = {}
    for name, regex in _PACK_RE.items():
        n = sum(int(m) for m in regex.findall(str(text)))
        if n:
            out[name] = n
    return out


def _parse(ts):
    try:
        return jdatetime.datetime.strptime(ts, _TS_FMT)
    except ValueError:
        return None


def _ad_entries(ext_path):
    """EXT csv -> {mobile: sorted entry timestamps}, excluded agencies dropped."""
    dfe = pd.read_csv(ext_path, encoding="utf-8-sig", dtype=str,
                      usecols=["تاریخ ورود", "موبایل", "عاملیت"]).fillna("")
    dfe = dfe[~dfe["عاملیت"].str.strip().isin(EXCLUDED_AGENCIES)]
    dfe = dfe.assign(at=inv._ts(dfe["تاریخ ورود"]), mobile=dfe["موبایل"].str.strip())
    return dfe.groupby("mobile")["at"].apply(sorted).to_dict()


def _is_renewal(row, ads, lookback_days):
    if not str(row["آخرین مشاوره"]).strip():
        return False
    collected_at = _parse(row["collected_at"])
    if collected_at is None:
        return False
    since = (collected_at - jdatetime.timedelta(days=lookback_days)).strftime(_TS_FMT)
    entries = ads.get(str(row["شماره مشتری"]).strip(), [])
    return not any(since <= at <= row["collected_at"] for at in entries)


def compute(raw_paths, slot_jdt):
    from . import requirements as req

    start, end = req.CAMPAIGN_START, req.CAMPAIGN_END
    df = inv.collected(inv.load_invoices(raw_paths[inv.INVOICES["HK"]], "HK"), start, end)
    registered = inv._ts(df["تاریخ ثبت"])
    df = df[(registered >= start.strftime(_TS_FMT)) & (registered <= end.strftime(_TS_FMT))].copy()
    df["registered_at"] = registered.reindex(df.index)
    # the website account is not an expert (no prize to anyone)
    df = df[~df["seller"].isin(NOT_EXPERTS)].copy()

    ads = _ad_entries(raw_paths["HK.EXT"])
    df = df[df.apply(_is_renewal, axis=1, args=(ads, req.LOOKBACK_DAYS))].copy() if len(df) else df
    df["packs"] = df["نام پکیج به همراه تعداد"].map(packs_of)
    df = df[df["packs"].map(bool)].copy()

    names = [name for name, _, _ in PACKAGES]
    for name in names:
        df[name] = df["packs"].map(lambda p, n=name: p.get(n, 0)).astype(int)
    df["package"] = df["packs"].map(lambda p: "، ".join(f"{n}" + (f" × {c}" if c > 1 else "") for n, c in p.items()))
    df["prize_toman"] = df["packs"].map(lambda p: sum(PRIZE[n] * c for n, c in p.items())).astype(int)
    df["commission_toman"] = df["packs"].map(lambda p: sum(commission(n) * c for n, c in p.items())).astype(int)
    df["income_toman"] = df["prize_toman"] + df["commission_toman"]

    invoices = df[["سریال فاکتور", "seller", "supervisor", "sarparast", "package", "amount_toman",
                   "نوع ثبت فاکتور", "نوع پرداخت", "registered_at", "collected_at", "آخرین مشاوره",
                   "commission_toman", "prize_toman", "income_toman"]].rename(
        columns={"سریال فاکتور": "serial", "seller": "کارشناس", "نوع پرداخت": "payment",
                 "نوع ثبت فاکتور": "entry", "آخرین مشاوره": "last_consultant"})
    invoices = invoices.sort_values(["collected_at", "serial"]).reset_index(drop=True)

    sums = ["invoices", "amount_toman", "commission_toman", "prize_toman", "income_toman"]
    if invoices.empty:
        table = pd.DataFrame(columns=["position", "کارشناس", "supervisor", "sarparast", *sums])
    else:
        table = (
            invoices.groupby("کارشناس", as_index=False)
            .agg(supervisor=("supervisor", inv._mode), sarparast=("sarparast", inv._mode),
                 invoices=("serial", "nunique"), amount_toman=("amount_toman", "sum"),
                 commission_toman=("commission_toman", "sum"), prize_toman=("prize_toman", "sum"),
                 income_toman=("income_toman", "sum"))
            .sort_values(["prize_toman", "invoices", "کارشناس"], ascending=[False, False, True])
            .reset_index(drop=True)
        )
        for col in sums:
            table[col] = table[col].round().astype(int)
        table["position"] = table.index + 1

    packages = pd.DataFrame([
        {"package": name, "price": price, "commission": commission(name), "prize": prize,
         "income": commission(name) + prize, "count": int(df[name].sum()) if len(df) else 0}
        for name, price, prize in PACKAGES
    ])
    packages["prize_total"] = packages["count"] * packages["prize"]

    return {
        "slot_jdt": slot_jdt,
        "period_start": start,
        "period_end": end,
        "campaign_end": end,
        "is_final": True,
        "table": table,
        "invoices": invoices,
        "packages": packages,
        "experts_count": len(table),
        "invoices_count": len(invoices),
        "total_prize_toman": int(invoices["prize_toman"].sum()) if len(invoices) else 0,
        "total_income_toman": int(invoices["income_toman"].sum()) if len(invoices) else 0,
    }


def build(raw_paths, slot_jdt):
    report = compute(raw_paths, slot_jdt)
    stamp = slot_jdt.strftime("%Y_%m_%d_%H%M")
    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    report["table"].to_csv(os.path.join(_OUTPUT_DIR, f"{stamp}.csv"), index=False, encoding="utf-8-sig")
    report["invoices"].to_csv(os.path.join(_OUTPUT_DIR, f"invoices_{stamp}.csv"), index=False,
                              encoding="utf-8-sig")
    return report
