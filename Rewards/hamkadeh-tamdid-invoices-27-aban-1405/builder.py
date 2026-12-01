"""Build per-invoice and per-expert totals for the 27 Aban renewal reward."""

import os
import re

import jdatetime
import pandas as pd

from Rewards import _invoices as inv

EXCLUDED_AGENCIES = ["wordpress", "tamdid", "سایت همکده"]
COMMISSION_PCT = 20
NOT_EXPERTS = {"سایت"}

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
_PACK_RE = {
    name: re.compile(r"دوره\s*" + r"\s*".join(name.split()) + r"[^,]*?با تعداد\s*-\s*(\d+)")
    for name, _, _ in PACKAGES
}

_HERE = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_HERE, "outputs", "_tables")
_TS_FMT = "%Y/%m/%d %H:%M:%S"


def commission(name):
    return PRICE[name] * COMMISSION_PCT // 100


def packs_of(text):
    """Parse package counts from «نام پکیج به همراه تعداد»."""
    out = {}
    for name, regex in _PACK_RE.items():
        count = sum(int(match) for match in regex.findall(str(text)))
        if count:
            out[name] = count
    return out


def _parse(timestamp):
    try:
        return jdatetime.datetime.strptime(timestamp, _TS_FMT)
    except ValueError:
        return None


def _ad_entries(ext_path):
    ads = pd.read_csv(
        ext_path,
        encoding="utf-8-sig",
        dtype=str,
        usecols=["تاریخ ورود", "موبایل", "عاملیت"],
    ).fillna("")
    ads = ads[~ads["عاملیت"].str.strip().isin(EXCLUDED_AGENCIES)]
    ads = ads.assign(at=inv._ts(ads["تاریخ ورود"]), mobile=ads["موبایل"].str.strip())
    return ads.groupby("mobile")["at"].apply(sorted).to_dict()


def _is_renewal(row, ads, lookback_days):
    if not str(row["آخرین مشاوره"]).strip():
        return False
    collected_at = _parse(row["collected_at"])
    if collected_at is None:
        return False
    since = (collected_at - jdatetime.timedelta(days=lookback_days)).strftime(_TS_FMT)
    customer = str(row["شماره مشتری"]).strip()
    return not any(since <= at <= row["collected_at"] for at in ads.get(customer, []))


def compute(raw_paths, slot_jdt):
    from . import requirements as req

    start, end = req.CAMPAIGN_START, req.CAMPAIGN_END
    invoices = inv.collected(
        inv.load_invoices(raw_paths[inv.INVOICES["HK"]], "HK"),
        start,
        end,
    )
    invoices["registered_at"] = inv._ts(invoices["تاریخ ثبت"])
    invoices = invoices[~invoices["seller"].isin(NOT_EXPERTS)].copy()

    ads = _ad_entries(raw_paths["HK.EXT"])
    if not invoices.empty:
        invoices = invoices[
            invoices.apply(_is_renewal, axis=1, args=(ads, req.LOOKBACK_DAYS))
        ].copy()
    invoices["packs"] = invoices["نام پکیج به همراه تعداد"].map(packs_of)
    invoices = invoices[invoices["packs"].map(bool)].copy()

    package_names = [name for name, _, _ in PACKAGES]
    for name in package_names:
        invoices[name] = invoices["packs"].map(lambda packs, key=name: packs.get(key, 0)).astype(int)
    invoices["package"] = invoices["packs"].map(
        lambda packs: "، ".join(
            name + (f" × {count}" if count > 1 else "") for name, count in packs.items()
        )
    )
    invoices["prize_toman"] = invoices["packs"].map(
        lambda packs: sum(PRIZE[name] * count for name, count in packs.items())
    ).astype(int)
    invoices["commission_toman"] = invoices["packs"].map(
        lambda packs: sum(commission(name) * count for name, count in packs.items())
    ).astype(int)
    invoices["income_toman"] = invoices["prize_toman"] + invoices["commission_toman"]

    invoice_rows = invoices[
        [
            "سریال فاکتور",
            "seller",
            "supervisor",
            "sarparast",
            "package",
            "amount_toman",
            "نوع ثبت فاکتور",
            "نوع پرداخت",
            "registered_at",
            "collected_at",
            "آخرین مشاوره",
            "commission_toman",
            "prize_toman",
            "income_toman",
        ]
    ].rename(
        columns={
            "سریال فاکتور": "serial",
            "seller": "کارشناس",
            "نوع پرداخت": "payment",
            "نوع ثبت فاکتور": "entry",
            "آخرین مشاوره": "last_consultant",
        }
    )
    invoice_rows = invoice_rows.sort_values(["collected_at", "serial"]).reset_index(drop=True)

    totals = ["invoices", "amount_toman", "commission_toman", "prize_toman", "income_toman"]
    if invoice_rows.empty:
        table = pd.DataFrame(columns=["position", "کارشناس", "supervisor", "sarparast", *totals])
    else:
        table = (
            invoice_rows.groupby("کارشناس", as_index=False)
            .agg(
                supervisor=("supervisor", inv._mode),
                sarparast=("sarparast", inv._mode),
                invoices=("serial", "nunique"),
                amount_toman=("amount_toman", "sum"),
                commission_toman=("commission_toman", "sum"),
                prize_toman=("prize_toman", "sum"),
                income_toman=("income_toman", "sum"),
            )
            .sort_values(["prize_toman", "invoices", "کارشناس"], ascending=[False, False, True])
            .reset_index(drop=True)
        )
        for column in totals:
            table[column] = table[column].round().astype(int)
        table["position"] = table.index + 1

    packages = pd.DataFrame(
        [
            {
                "package": name,
                "price": price,
                "commission": commission(name),
                "prize": prize,
                "income": commission(name) + prize,
                "count": int(invoices[name].sum()) if len(invoices) else 0,
            }
            for name, price, prize in PACKAGES
        ]
    )
    packages["prize_total"] = packages["count"] * packages["prize"]

    return {
        "slot_jdt": slot_jdt,
        "period_start": start,
        "period_end": end,
        "campaign_end": end,
        "is_final": True,
        "table": table,
        "invoices": invoice_rows,
        "packages": packages,
        "experts_count": len(table),
        "invoices_count": len(invoice_rows),
        "total_prize_toman": int(invoice_rows["prize_toman"].sum()) if len(invoice_rows) else 0,
        "total_income_toman": int(invoice_rows["income_toman"].sum()) if len(invoice_rows) else 0,
    }


def build(raw_paths, slot_jdt):
    report = compute(raw_paths, slot_jdt)
    stamp = slot_jdt.strftime("%Y_%m_%d_%H%M")
    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    report["table"].to_csv(
        os.path.join(_OUTPUT_DIR, f"{stamp}.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    report["invoices"].to_csv(
        os.path.join(_OUTPUT_DIR, f"invoices_{stamp}.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    return report
