"""
Shared invoice + seller helpers for every reward (user, 1405/08/18).

Rule set by the user:
- ALL money comes from the invoice table INV_SAL (54.INV_SAL_54 /
  HK.INV_SAL_HK) - every condition (approval, cancel, cartable, product,
  collection time) is applied on that table here.
- SaleR (54.SaleR_54 / HK.SaleR_HK) is only used to pick WHICH sellers count
  (active, in-person / remote, floor, gender) and for the answered-numbers
  count that the collection coefficient divides by.
- No more SP (smart panel) downloads.

Collection time («تاریخ وصول», fixed rule, user 1405/07/18):
- آنلاین        -> «تاریخ پرداخت»
- کارت به کارت  -> 5040 «تاریخ ثبت اطلاعات پرداختی» / HK «زمان ثبت اطلاعات واریزی»
- anything else (5040 «هدیه») -> «تاریخ وضعیت مالی» on 5040, none on HK
Financial-approval time is never a window limit; only the status must be
approved.

Also fixed by the user (1405/08/18): a cancelled invoice never counts, even
if it was paid and approved before the cancel; and there is NO filter on
SaleR «سیستم فروش» - every league counts.

INV_SAL is filtered server-side by invoice REGISTRATION date, so a reward
window must be downloaded starting LOOKBACK_DAYS earlier (measured
1405/08/18 on 20k 5040 invoices: 99.97% collected within 3 days of
registration, max 7) - see invoice_requirement().

Collection coefficient (verified 100% against the panel's own «ضریب وصولی»,
1405/08/18): cartable collected amount / answered numbers
(5040 SaleR «تعداد شماره جواب داده», HK SaleR «تعداد تماس جواب داده").
"""

import re

import pandas as pd

from core import context as ctx

LOOKBACK_DAYS = 15

INVOICES = {"54": "54.INV_SAL_54", "HK": "HK.INV_SAL_HK"}
SELLERS = {"54": "54.SaleR_54", "HK": "HK.SaleR_HK"}

_COLS = {
    "54": {
        "approved": "تایید مالی",
        "card_time": "تاریخ ثبت اطلاعات پرداختی",
        "supervisor": "سوپروایزران سازنده فاکتور",
        "sarparast": "سرپرست سازنده فاکتور",
        "fallback_time": "تاریخ وضعیت مالی",
    },
    "HK": {
        "approved": "تایید شده",
        "card_time": "زمان ثبت اطلاعات واریزی",
        "supervisor": "سوپروایزران ثبت کننده فاکتور",
        "sarparast": "سرپرستان ثبت کننده فاکتور",
        "fallback_time": None,
    },
}
_SELLER_COLS = {
    "54": {"name": "نام فروشنده", "label": "برچسب فروشنده", "status": "وضعیت فروشنده",
           "answered": "تعداد شماره جواب داده", "supervisor": "سوپروایزران", "sarparast": "سرپرستان"},
    "HK": {"name": "نام اپراتور", "label": "برچسب", "status": None,
           "answered": "تعداد تماس جواب داده", "supervisor": None, "sarparast": "سرپرست"},
}
FLOORS = ("همکف", "منفی یک")
GENDERS = ("زن", "مرد")
_TS_FMT = "%Y/%m/%d %H:%M:%S"
_CODE_RE = re.compile(r"(\d+)\(\d+\)")


# ---------------------------------------------------------------------------
# requirements
# ---------------------------------------------------------------------------

def invoice_requirement(company, period_start, period_end):
    """INV_SAL download for collections inside [period_start, period_end]."""
    return {
        "downloader": INVOICES[company],
        "period_start": ctx.shift_days(period_start, -LOOKBACK_DAYS),
        "period_end": period_end,
    }


def seller_requirement(company, period_start, period_end):
    return {"downloader": SELLERS[company], "period_start": period_start, "period_end": period_end}


# ---------------------------------------------------------------------------
# invoices
# ---------------------------------------------------------------------------

def _ts(series):
    """Normalise '1405-07-16 08:11:06' / '1405/07/16 08:11' to '1405/07/16 08:11:06'."""
    s = series.astype(str).str.strip().str.replace("-", "/", regex=False)
    return s.where(s.str.len() != 16, s + ":00")


def load_invoices(path, company, *, strict_serials=False):
    """INV_SAL csv -> one row per invoice with normalised helper columns:
    seller, supervisor, sarparast, amount_toman, cartable, valid, collected_at."""
    c = _COLS[company]
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str).fillna("")
    if strict_serials:
        df["سریال فاکتور"] = df["سریال فاکتور"].str.strip()
        if df["سریال فاکتور"].eq("").any():
            raise ValueError("همهٔ فاکتورها باید سریال داشته باشند.")
        df = df.drop_duplicates()
        if df["سریال فاکتور"].duplicated().any():
            raise ValueError("ردیف‌های متعارض برای یک سریال فاکتور وجود دارد.")
    df = df.drop_duplicates("سریال فاکتور").copy()
    for col in ("نوع پرداخت", "وضعیت مالی", "وضعیت فاکتور", "نوع ثبت فاکتور", "ثبت کننده"):
        df[col] = df[col].str.strip()

    kind = df["نوع پرداخت"]
    collected = pd.Series("", index=df.index)
    if c["fallback_time"]:
        collected = _ts(df[c["fallback_time"]])
    collected = collected.mask(kind == "آنلاین", _ts(df["تاریخ پرداخت"]))
    collected = collected.mask(kind == "کارت به کارت", _ts(df[c["card_time"]]))

    returned = df["فاکتور برگشتی"].str.strip().eq("1") if "فاکتور برگشتی" in df else pd.Series(False, index=df.index)
    df["seller"] = df["ثبت کننده"]
    df["supervisor"] = df[c["supervisor"]].str.strip()
    df["sarparast"] = df[c["sarparast"]].str.strip()
    df["amount_toman"] = pd.to_numeric(df["مبلغ فاکتور"], errors="coerce").fillna(0) / 10
    df["cartable"] = df["نوع ثبت فاکتور"] == "کارتابلی"
    df["collected_at"] = collected.where(collected.str.len() >= 16, "")
    df["valid"] = (
        (df["وضعیت مالی"] == c["approved"])
        & (df["وضعیت فاکتور"] != "لغو شده")
        & ~returned
        & (df["seller"] != "")
        & ~df["seller"].str.contains("(تست)", regex=False)
    )
    return df


def collected(df, period_start, period_end):
    """Valid invoices whose collection time falls inside the window (inclusive)."""
    start, end = period_start.strftime(_TS_FMT), period_end.strftime(_TS_FMT)
    at = df["collected_at"]
    return df[df["valid"] & (at != "") & (at >= start) & (at <= end)].copy()


def has_product(df, codes):
    """5040 only: invoice contains any of the product codes («کد محصولات» like '9370998(1)')."""
    codes = set(codes)
    return df["کد محصولات"].map(lambda v: bool(codes.intersection(_CODE_RE.findall(str(v)))))


def _mode(series):
    values = series[series.astype(str).str.strip() != ""]
    return values.mode().iloc[0] if not values.empty else ""


def per_seller(df):
    """Collected invoices -> per seller: paid / cartable_paid (toman), counts,
    most common supervisor / sarparast."""
    if df.empty:
        return pd.DataFrame(columns=["seller", "paid", "cartable_paid", "invoices", "cartable_invoices",
                                     "supervisor", "sarparast"])
    df = df.assign(cartable_amount=df["amount_toman"].where(df["cartable"], 0),
                   cartable_one=df["cartable"].astype(int))
    return (
        df.groupby("seller", as_index=False)
        .agg(paid=("amount_toman", "sum"), cartable_paid=("cartable_amount", "sum"),
             invoices=("سریال فاکتور", "nunique"), cartable_invoices=("cartable_one", "sum"),
             supervisor=("supervisor", _mode), sarparast=("sarparast", _mode))
    )


# ---------------------------------------------------------------------------
# sellers (SaleR)
# ---------------------------------------------------------------------------

def _tags(value):
    return [t.strip() for t in str(value).split(",") if t.strip()]


def load_sellers(path, company):
    """SaleR csv -> one row per seller name: active, remote, floor, gender,
    answered (coefficient denominator), supervisor, sarparast, label."""
    c = _SELLER_COLS[company]
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str).fillna("")
    out = pd.DataFrame({"seller": df[c["name"]].str.strip()})
    tags = df[c["label"]].map(_tags)
    out["label"] = df[c["label"]].str.strip()
    out["remote"] = tags.map(lambda t: "دورکار" in t)
    out["floor"] = tags.map(lambda t: next((x for x in t if x in FLOORS), ""))
    out["gender"] = tags.map(lambda t: next((x for x in t if x in GENDERS), ""))
    out["active"] = (df[c["status"]].str.strip() == "فعال") if c["status"] else True
    out["answered"] = pd.to_numeric(df[c["answered"]], errors="coerce").fillna(0)
    out["seller_supervisor"] = df[c["supervisor"]].str.strip() if c["supervisor"] else ""
    out["seller_sarparast"] = df[c["sarparast"]].str.strip() if c["sarparast"] else ""
    out = out[out["seller"] != ""]
    # one row per name: keep the active one first, sum answered across duplicates
    out = out.sort_values("active", ascending=False)
    answered = out.groupby("seller")["answered"].sum()
    out = out.drop_duplicates("seller").set_index("seller")
    out["answered"] = answered
    return out.reset_index()


def sales_experts(sellers, company):
    """Select seller identities that have a sales role or a sales reporting line."""
    tags = sellers["label"].map(
        lambda label: _tags(label.replace("name", ",") if company == "HK" else label)
    )
    sales_roles = {"دورکار", "VIP", *FLOORS, "همکف شرقی", "همکف غربی"}
    has_role = tags.map(lambda values: bool(sales_roles.intersection(values)))
    supervisor = sellers["seller_supervisor"]
    manager = sellers["seller_sarparast"]
    assigned = (
        supervisor.ne("") & manager.ne("")
        & ~supervisor.str.contains("تست", regex=False)
        & ~manager.str.contains("تست", regex=False)
    )
    names = sellers["seller"].str.replace("ي", "ی", regex=False)
    excluded = names.str.contains(r"^سایت|تست", regex=True) | names.eq("همکده")
    return sellers[(has_role | assigned) & ~excluded]


def in_person(sellers):
    """Not remote, tagged همکف or منفی یک - or tagged VIP - no «تست» in the name.

    VIP sellers (label «VIP,زن» / «VIP,مرد», no floor tag) ARE in-person
    (user 1405/08/20) - before this they were silently dropped from every
    in-person reward.

    NO active/inactive filter (user 1405/08/18): anyone with an invoice in
    the window was active then, and a seller deactivated mid-reward must
    stay in the list."""
    vip = sellers["label"].map(lambda v: "VIP" in _tags(v))
    if "floor" in sellers:
        sellers = sellers.assign(floor=sellers["floor"].mask((sellers["floor"] == "") & vip, "VIP"))
    return sellers[~sellers["remote"] & (sellers["floor"] != "")
                   & ~sellers["seller"].str.contains("تست", regex=False)]


def coefficient(cartable_paid_toman, answered):
    """Collection coefficient in toman per answered number (0 when nothing answered)."""
    answered = pd.to_numeric(answered, errors="coerce").fillna(0)
    return (cartable_paid_toman / answered.where(answered > 0)).fillna(0)


# ---------------------------------------------------------------------------
# drop-in replacement for the old SP.*.SPK table
# ---------------------------------------------------------------------------

SPK_TOTAL_ROW = {"54": "5040", "HK": "همکده"}


def spk_requirements(company, period_start, period_end):
    return [invoice_requirement(company, period_start, period_end),
            seller_requirement(company, period_start, period_end)]


def spk_like(raw_paths, company, period_start, period_end):
    """Same columns/units as the old smart-panel SPK csv, computed from
    INV_SAL + SaleR, so a reward's ranking logic runs unchanged:
      AAName, supervisor__name,
      paid / cartable_paid  -> million toman (collected in the window),
      paid_coe              -> thousand toman per answered number,
    plus the company total row (AAName "5040" / "همکده") the builders drop.
    Validated 1405/08/18 against 12 previous rewards (user approved)."""
    per = per_seller(collected(load_invoices(raw_paths[INVOICES[company]], company),
                               period_start, period_end)).set_index("seller")
    sellers = load_sellers(raw_paths[SELLERS[company]], company).set_index("seller")
    names = sorted(set(per.index) | set(sellers.index[sellers["answered"] > 0]))

    cart = per["cartable_paid"].reindex(names).fillna(0)
    answered = sellers["answered"].reindex(names).fillna(0)
    table = pd.DataFrame({
        "AAName": names,
        "supervisor__name": per["supervisor"].reindex(names).fillna("").values,
        "paid": per["paid"].reindex(names).fillna(0).values / 1e6,
        "cartable_paid": cart.values / 1e6,
        "paid_coe": coefficient(cart, answered).values / 1000,
    })
    total = pd.DataFrame([{"AAName": SPK_TOTAL_ROW[company], "supervisor__name": "",
                           "paid": table["paid"].sum(), "cartable_paid": table["cartable_paid"].sum(),
                           "paid_coe": 0.0}])
    return pd.concat([total, table], ignore_index=True)
