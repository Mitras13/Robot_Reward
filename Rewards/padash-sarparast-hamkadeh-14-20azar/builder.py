from dataclasses import dataclass
from fractions import Fraction

import pandas as pd

from Rewards import _invoices as invoices
from core.reward_helpers import norm_name

from .requirements import START, CLOSE, VPS
from .teams import TEAMS, Team, team_key

AWARDS = (0, 15_000_000, 20_000_000)
CALL_ID = "شناسه"
CALL_STATUS = "وضعیت تماس"
CALL_TIME = "زمان ایجاد تماس"
CALL_TEAM = "سرپرست"
TIME_FORMAT = "%Y/%m/%d %H:%M:%S"


@dataclass(frozen=True)
class Result:
    team: Team
    answered: int
    total_paid: float
    cartable_paid: float
    coefficient_change: Fraction | float | None = None

    @property
    def target_tier(self):
        return sum(self.answered >= target for target in self.team.targets)

    @property
    def award(self):
        if self.coefficient_change is None or self.coefficient_change < -7:
            return 0
        return AWARDS[self.target_tier]


def load_answered_calls(path):
    calls = pd.read_csv(path, encoding="utf-8-sig", dtype=str,
                        usecols=[CALL_ID, CALL_STATUS, CALL_TIME, CALL_TEAM]).fillna("")
    calls = calls[calls[CALL_STATUS].map(norm_name).eq("جواب داده")].copy()
    calls[CALL_ID] = calls[CALL_ID].str.strip()
    if calls[CALL_ID].eq("").any():
        raise ValueError("تماس پاسخ‌داده بدون شناسه در خروجی VPS")
    calls[CALL_TIME] = calls[CALL_TIME].str.strip().str.replace("-", "/", regex=False)
    if not calls[CALL_TIME].str.fullmatch(r"\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}").all():
        raise ValueError("زمان ایجاد تماس پاسخ‌داده در خروجی VPS معتبر نیست")
    return calls.drop_duplicates(CALL_ID)


def in_window(frame, time_column, start, end):
    timestamp = frame[time_column]
    return frame[(timestamp >= start.strftime(TIME_FORMAT)) & (timestamp < end.strftime(TIME_FORMAT))]


def answered_calls(calls, start, end):
    window = in_window(calls, CALL_TIME, start, end)
    return window.groupby(window[CALL_TEAM].map(team_key)).size()


def paid_totals(paid, start, end):
    window = in_window(paid, "collected_at", start, end)
    keys = window["sarparast"].map(team_key)
    rials = (window["amount_toman"] * 10).round().astype("int64")
    return rials.groupby(keys).sum(), rials.where(window["cartable"], 0).groupby(keys).sum()


def coefficient_change(team_rials, team_calls, company_rials, company_calls):
    if not team_calls or not company_calls or company_rials <= 0:
        return None
    ratio = Fraction(team_rials * company_calls, company_rials * team_calls)
    return (ratio - 1) * 100


def build(raw_paths, slot_jdt):
    end = min(slot_jdt, CLOSE)
    call_rows = load_answered_calls(raw_paths[VPS])
    calls = answered_calls(call_rows, START, end)
    raw = invoices.load_invoices(raw_paths[invoices.INVOICES["HK"]], "HK", strict_serials=True)
    paid = invoices.collected(raw, START, end)
    total, cartable = paid_totals(paid, START, end)
    company_cartable = int(cartable.sum())
    company_calls = int(calls.sum())
    results = []
    for team in TEAMS:
        key = team_key(team.name)
        answered = int(calls.get(key, 0))
        current_rials = int(cartable.get(key, 0))
        change = coefficient_change(current_rials, answered, company_cartable, company_calls)
        results.append(Result(team, answered, int(total.get(key, 0)) / 10,
                              current_rials / 10, change))
    return slot_jdt, results
