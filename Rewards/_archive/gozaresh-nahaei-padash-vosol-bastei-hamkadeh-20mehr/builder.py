"""
gozaresh-nahaei-padash-vosol-bastei-hamkadeh-20mehr/builder.py

Rebuilds the 1405/07/20 16:05 final report with the source reward's own
builder, from the fixed raw file in requirements.RAW_PATH.
"""

import importlib

import jdatetime

from .requirements import RAW_PATH

SOURCE_REWARD = "padash-vosol-bastei-karshenasan-hamkadeh-19mehr"
FINAL_SLOT = jdatetime.datetime(1405, 7, 20, 16, 5)


def build(raw_paths, slot_jdt):
    src = importlib.import_module(f"Rewards.{SOURCE_REWARD}.builder")
    return src.build({"HK.FCP": RAW_PATH}, FINAL_SLOT)
