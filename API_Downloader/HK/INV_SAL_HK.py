"""Hamkadeh invoice list by creation date - INV_SAL.

Adapted 1405/08/18 (user request) from an INV_SAL_HK.py written for another
project (parquet helpers / `context.now_jalali` don't exist here).
Same endpoint and params as API_Downloader/HK/FCR.py (cookie auth, like
that file); kept as its own report code so its raw files are separate.
"""

from ..downloader_common import download_with_retry
from ..downloader_core import fetch_generic, api_datetime_str

URL = "https://api.hamkadeh.com/api/v1.1/factor/index"
METHOD = "GET"
COMPANY_CODE = "HK"
REPORT_CODE = "INV_SAL"


def build_params(period_start, period_end):
    return {
        "export_data": "1",
        "start_created_at": api_datetime_str(period_start),
        "end_created_at": api_datetime_str(period_end),
    }


def fetch(context, period_start, period_end):
    """Standard contract every downloader implements."""

    def attempt():
        return fetch_generic(
            url=URL,
            method=METHOD,
            company_code=COMPANY_CODE,
            report_code=REPORT_CODE,
            period_start=period_start,
            period_end=period_end,
            build_params=build_params,
            json_body={},
        )

    label = f"{REPORT_CODE}_{COMPANY_CODE}"
    return download_with_retry(attempt, max_retries=3, delay_seconds=30, label=label)
