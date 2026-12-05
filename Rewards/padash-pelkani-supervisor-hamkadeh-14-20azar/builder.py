import csv
import re
from decimal import Decimal
from pathlib import Path

from Rewards import _invoices as invoices
from core.reward_helpers import norm_name

from .requirements import START, CLOSE

TARGETS = Path(__file__).with_name("targets.csv")
TOMAN_PER_WORKBOOK_UNIT = 1_000_000
NAME_ALIASES = {
    "امین افخمی نائینی": "امین افخمی",
    "نسیم فاتح نیا راویز": "نسیم فاتح نیا",
    "سیدامین طاهری": "سید امین طاهری",
    "سکینه یحیائی": "سکینه یحیایی",
}


def supervisor_key(name):
    name = norm_name(name.replace("ي", "ی").replace("ك", "ک").replace("\u200c", " "))
    name = re.sub(r"\s+[A-Z]{1,2}\+?$", "", name).replace("*", "").strip()
    return NAME_ALIASES.get(name, name)


def load_targets():
    with TARGETS.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            tiers = tuple(
                tuple(int(Decimal(row[f"{kind}_{level}"]) * TOMAN_PER_WORKBOOK_UNIT)
                      for kind in ("target", "award"))
                for level in range(1, 4)
            )
            yield row["name"], tiers


def achieved_tier(collected, tiers):
    return max((level for level, (target, _) in enumerate(tiers, 1)
                if collected >= target), default=0)


def build(raw_paths, slot_jdt):
    end = min(slot_jdt, CLOSE)
    raw = invoices.load_invoices(raw_paths[invoices.INVOICES["HK"]], "HK", strict_serials=True)
    paid = invoices.collected(raw, START, end)
    if end == CLOSE:
        paid = paid[paid["collected_at"] < CLOSE.strftime("%Y/%m/%d %H:%M:%S")]
    # Sum in rials so comparisons stay exact even when the source has fractional tomans.
    rials = (paid["amount_toman"] * 10).round().astype("int64")
    totals = rials.groupby(paid["supervisor"].map(supervisor_key)).sum()
    rows = []
    for name, tiers in load_targets():
        collected = int(totals.get(supervisor_key(name), 0)) / 10
        if collected.is_integer():
            collected = int(collected)
        level = achieved_tier(collected, tiers)
        rows.append((name, collected, tiers, level, tiers[level - 1][1] if level else 0))
    return end, rows
