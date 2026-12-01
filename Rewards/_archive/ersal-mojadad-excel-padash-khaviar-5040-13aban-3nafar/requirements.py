"""
ersal-mojadad-excel-padash-khaviar-5040-13aban-3nafar/requirements.py

One-off (user 2026-11-07 = 1405/08/16): resend the final report of
padash-khaviar-5040-13aban as xlsx only, from a fresh 54.FCR download, to
پگاه خزائی, لیلا اکبرلو and میترا سرخوش. Same window as the source reward.
"""

import importlib

SOURCE_REWARD = "padash-khaviar-5040-13aban"


def get_requirements(slot_jdt):
    return importlib.import_module(f"Rewards.{SOURCE_REWARD}.requirements").get_requirements(slot_jdt)
