"""
ersal-mojadad-gozareshat-nahaei-mehr-3nafar/builder.py

Runs the SAME calculation code as each source reward / report (see
requirements.py), so these final numbers can never disagree with theirs -
only the data is fresher. Every builder is loaded as a PRIVATE module copy
(same pattern as gozaresh-jame-padash-hamkadeh-mehr/builder.py) whose
output dir points into THIS reward's outputs/_tables/, so no source
reward's outputs/ (which feed their own rank-change lines) is touched.

Each source clamps its window to its own CAMPAIGN_END, so passing today's
slot_jdt always yields the final (نتیجه نهایی) report.
"""

import importlib
import importlib.util
import os
import re

import pandas as pd

from .requirements import ZARIB_HAMKADEH

_HERE = os.path.dirname(os.path.abspath(__file__))
_REWARDS_DIR = os.path.dirname(_HERE)
_WORK_DIR = os.path.join(_HERE, "outputs", "_tables")

JAME_5040 = "gozaresh-jame-padash-zaribvosoli-5040"
JAME_ZARIB_HAMKADEH = "gozaresh-jame-padash-zaribvosoli-hamkadeh"
GROUP1 = "padash-supervisor-hamkadeh-goroh1-11-30mehr"
GROUP2 = "padash-supervisor-hamkadeh-goroh2-11-30mehr"
SARPARAST = "padash-sarparast-hamkadeh-11-30mehr"


def _private_builder(reward_id, dir_attr):
    package = f"Rewards.{reward_id}"
    importlib.import_module(package)
    spec = importlib.util.spec_from_file_location(
        f"{package}._3nafar_builder_copy", os.path.join(_REWARDS_DIR, reward_id, "builder.py"),
    )
    module = importlib.util.module_from_spec(spec)
    module.__package__ = package
    spec.loader.exec_module(module)
    setattr(module, dir_attr, os.path.join(_WORK_DIR, reward_id))
    return module


def _key(name):
    return re.sub(r"[\s*]", "", str(name))


def _canonical_copy(raw_path, column, canonical_names, tag):
    """The panel re-rates teams/supervisors with star badges AFTER a campaign
    (1405/08/03: «پرسپولیس****A+» -> «پرسپولیس*****A+», «سهند صدری*** A+» ->
    «**** A+», ...), and the source builders match names exactly against
    the frozen 11 مهر baseline - so a fresh download silently zeroes those
    teams. Writes a copy of raw_path with every name in `column` mapped back
    to its campaign-time spelling (match ignoring stars/whitespace)."""
    by_key = {_key(n): n for n in canonical_names}
    df = pd.read_csv(raw_path, encoding="utf-8-sig")
    df[column] = df[column].map(lambda v: by_key.get(_key(v), v) if pd.notna(v) else v)
    os.makedirs(_WORK_DIR, exist_ok=True)
    out = os.path.join(_WORK_DIR, f"{tag}_{os.path.basename(raw_path)}")
    df.to_csv(out, index=False, encoding="utf-8-sig")
    return out


def _supervisor_names():
    names = []
    for reward_id in (GROUP1, GROUP2):
        path = os.path.join(_REWARDS_DIR, reward_id, "baseline_counts.csv")
        names += pd.read_csv(path, encoding="utf-8-sig")["supervisor"].tolist()
    return names


def _sarparast_names():
    path = os.path.join(_REWARDS_DIR, SARPARAST, "reference_fcp_1405_06_21_to_07_10.csv")
    return pd.read_csv(path, encoding="utf-8-sig")["سرپرستان ثبت کننده فاکتور"].dropna().unique().tolist()


def build(raw_paths, slot_jdt):
    raw_paths = dict(raw_paths)
    raw_paths["SP.HK.SPK"] = _canonical_copy(raw_paths["SP.HK.SPK"], "supervisor__name", _supervisor_names(), "canon")
    raw_paths["HK.FCP"] = _canonical_copy(raw_paths["HK.FCP"], "سرپرستان ثبت کننده فاکتور", _sarparast_names(), "canon")

    z_req = importlib.import_module(f"Rewards.{ZARIB_HAMKADEH}.requirements")
    # "SP.HK.SPK#zarib" lets a caller pin an already-downloaded file
    # (ersal-mojadad-excel-nahaei-mehr-3nafar); otherwise fetched fresh.
    zarib_hk_spk = raw_paths.get("SP.HK.SPK#zarib") or importlib.import_module("API_Downloader.SP.HK.SPK").fetch(
        None, z_req.CAMPAIGN_START, z_req.CAMPAIGN_END,
    )

    g1b = _private_builder(GROUP1, "_OUTPUT_DIR")
    g2b = _private_builder(GROUP2, "_OUTPUT_DIR")
    sb = _private_builder(SARPARAST, "_OUTPUT_DIR")
    spk = {"SP.HK.SPK": raw_paths["SP.HK.SPK"]}
    jame_req = importlib.import_module("Rewards.gozaresh-jame-padash-hamkadeh-mehr.requirements")
    _, jame_end = jame_req.period_for_slot(slot_jdt)

    return {
        "slot_jdt": slot_jdt,
        "zarib_5040": _private_builder(JAME_5040, "_WORK_DIR").build(
            {"SP.54.SPK": raw_paths["SP.54.SPK"]}, slot_jdt),
        "zarib_hamkadeh": _private_builder(JAME_ZARIB_HAMKADEH, "_WORK_DIR").build(
            {"SP.HK.SPK": zarib_hk_spk}, slot_jdt),
        # same dict shape gozaresh-jame-padash-hamkadeh-mehr/render.py expects
        "jame_hamkadeh": {
            "slot_jdt": slot_jdt,
            "period_end": jame_end,
            "group1": g1b.build(spk, slot_jdt),
            "group2": g2b.build(spk, slot_jdt),
            "sarparast": sb.build({"HK.FCP": raw_paths["HK.FCP"]}, slot_jdt),
            "modules": {"group1": g1b, "group2": g2b, "sarparast": sb},
        },
    }
