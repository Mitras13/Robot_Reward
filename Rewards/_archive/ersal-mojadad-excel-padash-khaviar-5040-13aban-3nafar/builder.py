"""
ersal-mojadad-excel-padash-khaviar-5040-13aban-3nafar/builder.py

The prize table comes from the source reward's own build(), so the formula
stays in one place (it also writes its usual csv into the source's outputs/).
Only the «سوپروایزر» column is added here, for the xlsx.
"""

import importlib

import pandas as pd

from .requirements import SOURCE_REWARD

_OWNER_COL = "ثبت کننده"
_SUPERVISOR_COL = "سوپروایزران سازنده فاکتور"


def _supervisors(raw_path):
    """{کارشناس: most common non-empty supervisor in the raw file}"""
    df = pd.read_csv(raw_path, encoding="utf-8-sig", dtype=str,
                     usecols=[_OWNER_COL, _SUPERVISOR_COL]).fillna("")
    df = df[df[_SUPERVISOR_COL].str.strip() != ""]
    return df.groupby(_OWNER_COL)[_SUPERVISOR_COL].agg(lambda s: " ".join(s.mode().iat[0].split())).to_dict()


def build(raw_paths, slot_jdt):
    report = importlib.import_module(f"Rewards.{SOURCE_REWARD}.builder").build(raw_paths, slot_jdt)
    supervisors = _supervisors(raw_paths["54.FCR"])
    report["table"]["سوپروایزر"] = report["table"]["کارشناس"].map(supervisors).fillna("")
    return report
