"""
gozaresh-jame-padash-zaribvosoli-hamkadeh/builder.py

Runs the SAME builder as padash-zaribvosoli-hamkadeh-11-25mehr, so this
report can never disagree with what کارشناسان were told. Loaded as a
PRIVATE module copy whose _OUTPUT_DIR points into this reward's own
outputs/ (same pattern as gozaresh-jame-padash-zaribvosoli-5040) - the
source reward's own outputs/ folder, whose per-slot CSVs feed its own
rank-change lines, is never touched.
"""

import importlib
import importlib.util
import os

from .requirements import SOURCE_REWARD

_HERE = os.path.dirname(os.path.abspath(__file__))
_REWARDS_DIR = os.path.dirname(_HERE)
_WORK_DIR = os.path.join(_HERE, "outputs", "_tables")


def _private_builder():
    package = f"Rewards.{SOURCE_REWARD}"
    importlib.import_module(package)
    spec = importlib.util.spec_from_file_location(
        f"{package}._jame_builder_copy", os.path.join(_REWARDS_DIR, SOURCE_REWARD, "builder.py"),
    )
    module = importlib.util.module_from_spec(spec)
    module.__package__ = package
    spec.loader.exec_module(module)
    module._OUTPUT_DIR = _WORK_DIR
    return module


def build(raw_paths, slot_jdt):
    builder = _private_builder()
    report = builder.build(raw_paths, slot_jdt)
    report["increase_pct_for_rank"] = builder.increase_pct_for_rank
    report["base_commission_pct"] = builder.BASE_COMMISSION_PCT
    return report
