"""Hamkadeh seller sales statistics (SaleR) - one row per seller.

Adapted 1405/08/18 (user request) from a SaleR_HK.py written for another
project (it imported `context.now_jalali` and parquet helpers that do not
exist here). Follows this project's downloader contract:
fetch(context, period_start, period_end) -> raw CSV path.

The endpoint answers with an .xlsx file -> fetch_generic_excel (re-saved as
utf-8-sig CSV, every column as str). Dates go at minute precision, as in the
original captured request.
"""

from ..downloader_common import download_with_retry
from ..daily_chunks import fetch_daily
from ..downloader_core import fetch_generic_excel

URL = "https://api.hamkadeh.com/api/statistic/seller/sales"
METHOD = "GET"
COMPANY_CODE = "HK"
REPORT_CODE = "SaleR"


def _minute_str(jdt):
    return jdt.togregorian().strftime("%Y-%m-%d %H:%M")


def build_params(period_start, period_end):
    return {
        "export_data": "1",
        "start_date": _minute_str(period_start),
        "end_date": _minute_str(period_end),
    }


def fetch(context, period_start, period_end):
    """Standard contract every downloader implements. Bearer auth (tokenHK.txt).

    Same daily-chunk behaviour as 54.SaleR_54 (merged CSV, one row per
    seller per day; readers sum per seller)."""
    return fetch_daily(_fetch_one, COMPANY_CODE, REPORT_CODE, period_start, period_end)


def _fetch_one(period_start, period_end):
    def attempt():
        return fetch_generic_excel(
            url=URL,
            method=METHOD,
            company_code=COMPANY_CODE,
            report_code=REPORT_CODE,
            period_start=period_start,
            period_end=period_end,
            build_params=build_params,
            auth_mode="bearer",
        )

    label = f"{REPORT_CODE}_{COMPANY_CODE}"
    return download_with_retry(attempt, max_retries=3, delay_seconds=30, label=label)
