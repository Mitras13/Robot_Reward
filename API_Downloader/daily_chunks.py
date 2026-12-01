"""Download a long window as one-day chunks and merge them into one CSV.

Why (1405/08/18): 5040's sale-data endpoint (SaleR) answers HTTP 502 for
windows longer than about a week (gateway timeout), while one day takes
well under a minute. Per-seller counts from daily chunks sum to the
whole-window figure for 99.2% of sellers (answered numbers: 18,677 vs
18,669 over 1.5 days), so the merged file keeps one row per seller PER DAY
and readers sum per seller.

A chunk that is a full, already-finished day is cached under
raw_data/{report}/{company}/_days/ and reused, so a month-to-date window
only downloads the days not seen before.
"""

import datetime
import os
import shutil

import pandas as pd

from core.context import now_jalali
from .downloader_core import build_raw_filename, build_raw_path

_ONE_DAY = datetime.timedelta(days=1)


def _day_chunks(period_start, period_end):
    chunks = []
    cur = period_start
    while cur <= period_end:
        day_end = cur.replace(hour=23, minute=59, second=59)
        end = min(day_end, period_end)
        chunks.append((cur, end))
        cur = (cur + _ONE_DAY).replace(hour=0, minute=0, second=0)
    return chunks


def fetch_daily(fetch_one, company_code, report_code, period_start, period_end):
    """fetch_one(start, end) -> csv path. Returns the merged csv path."""
    chunks = _day_chunks(period_start, period_end)
    if len(chunks) == 1:
        return fetch_one(period_start, period_end)

    cache_dir = os.path.join(os.path.dirname(build_raw_path(company_code, report_code, "x")), "_days")
    os.makedirs(cache_dir, exist_ok=True)
    today = now_jalali().replace(hour=0, minute=0, second=0, microsecond=0)

    frames = []
    for start, end in chunks:
        full_day = (start.hour, start.minute, start.second) == (0, 0, 0) and (end.hour, end.minute, end.second) == (23, 59, 59)
        closed = full_day and end < today
        cached = os.path.join(cache_dir, start.strftime("%Y%m%d") + ".csv")
        if closed and os.path.exists(cached):
            path = cached
        else:
            path = fetch_one(start, end)
            if closed:
                shutil.copyfile(path, cached)
        frame = pd.read_csv(path, encoding="utf-8-sig", dtype=str).fillna("")
        frame["بازه دانلود"] = start.strftime("%Y/%m/%d")
        frames.append(frame)

    merged = pd.concat(frames, ignore_index=True)
    filename = build_raw_filename(company_code, report_code, period_start, period_end, now_jalali())
    save_path = build_raw_path(company_code, report_code, filename)
    merged.to_csv(save_path, index=False, encoding="utf-8-sig")
    return save_path
