"""
ersal-mojadad-excel-nahaei-mehr-3nafar/requirements.py

One-off (user 2026-10-25 = 1405/08/03): resend ONLY the xlsx files of
ersal-mojadad-gozareshat-nahaei-mehr-3nafar to the same 3 people, now with
the commission columns «درصد مازاد بر پورسانت» and «مبلغ مازاد بر پورسانت -
پاداش خالص» on the two commission-based rewards (and همکده ضریب وصولی money
fixed from میلیون تومان to تومان). Built from the EXACT raw files of that
reward's 09:30 run, so every number matches the PDFs already sent - no new
download.
"""

import os

_RAW = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "raw_data")

RAW_PATHS = {
    "SP.HK.SPK": os.path.join(_RAW, "SPK", "HK", "HK_SPK_140507110000_140507302359_14050803093001.csv"),
    "HK.FCP": os.path.join(_RAW, "FCP", "HK", "HK_FCP_140507110000_140507302359_14050803093009.csv"),
    "SP.54.SPK": os.path.join(_RAW, "SPK", "54", "54_SPK_140507180000_140507302359_14050803093043.csv"),
    "SP.HK.SPK#zarib": os.path.join(_RAW, "SPK", "HK", "HK_SPK_140507110000_140507252359_14050803093121.csv"),
}


def get_requirements(slot_jdt):
    return []
