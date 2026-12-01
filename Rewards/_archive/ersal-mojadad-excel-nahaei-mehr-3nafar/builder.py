"""
ersal-mojadad-excel-nahaei-mehr-3nafar/builder.py

Same builder as ersal-mojadad-gozareshat-nahaei-mehr-3nafar, fed the pinned
09:30 raw files (see requirements.py).
"""

import importlib

from . import _fresh

import jdatetime

from .requirements import RAW_PATHS

SOURCE_REWARD = "ersal-mojadad-gozareshat-nahaei-mehr-3nafar"


def build(raw_paths, slot_jdt):
    report = _fresh.load("builder").build(dict(RAW_PATHS), slot_jdt)
    report["data_jdt"] = jdatetime.datetime(1405, 8, 3, 9, 30)  # when RAW_PATHS were downloaded
    return report
