from Rewards import _invoices as invoices
from core.reward_helpers import norm_name

from .requirements import START, CLOSE

TIERS = (
    (18_300_000_000, 15_000_000),
    (19_000_000_000, 20_000_000),
    (19_500_000_000, 25_000_000),
    (20_000_000_000, 30_000_000),
)
MANAGER_COLUMN = "مدیر فروش"
MANAGER_NAMES = ("شاهین قاسمی ده‌چشمه", "عرفان مهدی‌پور")
MANAGER_KEYS = ("شاهین قاسمی", "عرفان مهدی پور")


def tier_for(paid_rials):
    return max((level for level, (threshold, _) in enumerate(TIERS, 1)
                if paid_rials >= threshold * 10), default=0)


def toman(rials):
    return rials // 10 if rials % 10 == 0 else rials / 10


def manager_collections(paid, rials):
    names = paid[MANAGER_COLUMN].map(
        lambda value: norm_name(value.replace("\u200c", " ").replace("ي", "ی").replace("ك", "ک"))
    )
    return tuple(
        toman(int(rials[names.eq(key) | names.str.startswith(key + " ")].sum()))
        for key in MANAGER_KEYS
    )


def build(raw_paths, slot_jdt):
    raw = invoices.load_invoices(raw_paths[invoices.INVOICES["HK"]], "HK", strict_serials=True)
    paid = invoices.collected(raw, START, min(slot_jdt, CLOSE))
    if slot_jdt >= CLOSE:
        paid = paid[paid["collected_at"] < CLOSE.strftime("%Y/%m/%d %H:%M:%S")]
    rials = (paid["amount_toman"] * 10).round().astype("int64")
    paid_rials = int(rials.sum())
    level = tier_for(paid_rials)
    award = TIERS[level - 1][1] if level else 0
    return slot_jdt, toman(paid_rials), level, award, manager_collections(paid, rials)
