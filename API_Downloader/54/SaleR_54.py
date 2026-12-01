"""5040 sale-data report (SaleR) - one row per seller, with the seller label
(دورکار / همکف / منفی یک, زن / مرد), seller status (فعال / غیرفعال) and the
per-seller cartable collection totals for the requested window.

Adapted 1405/08/18 (user request) from a SaleR_54.py written for another
project: that version imported `context.now_jalali` and parquet helpers that
do not exist here. This one follows this project's downloader contract
(fetch(context, period_start, period_end) -> raw CSV path) like every other
module in API_Downloader/54/.

Same endpoint and params as API_Downloader/54/sale_data.py (report code SDT).
The endpoint answers with an .xlsx file, so it goes through
fetch_generic_excel (re-saved as utf-8-sig CSV, all columns as str).
Money columns are in RIAL.
"""

from ..downloader_common import download_with_retry
from ..daily_chunks import fetch_daily
from ..downloader_core import fetch_generic_excel, api_datetime_str

URL = "https://api.5040.me/api/reports/sale-data"
METHOD = "GET"
COMPANY_CODE = "54"
REPORT_CODE = "SaleR"


def build_params(period_start, period_end):
    return {
        "report": "1",
        "filter": "1",
        "startDate": api_datetime_str(period_start),
        "endDate": api_datetime_str(period_end),
    }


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


def fetch(context, period_start, period_end):
    """Standard contract every downloader implements. Bearer auth (token54.txt).

    Windows longer than a day are fetched as daily chunks (the endpoint 502s
    on ~week-long windows) - the merged CSV has one row per seller per day;
    readers sum per seller (Rewards/_invoices.load_sellers does)."""
    return fetch_daily(_fetch_one, COMPANY_CODE, REPORT_CODE, period_start, period_end)
