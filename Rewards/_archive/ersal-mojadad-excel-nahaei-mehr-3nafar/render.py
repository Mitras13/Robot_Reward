"""
ersal-mojadad-excel-nahaei-mehr-3nafar/render.py

Only the 6 xlsx files (full reward name + exact window in each file name and
caption), to the same 3 recipients as the source reward.
"""

import importlib

from . import _fresh

SOURCE_REWARD = "ersal-mojadad-gozareshat-nahaei-mehr-3nafar"


def render(report, reward_id, slot):
    return _fresh.load("render").render(
        report, reward_id, slot, with_pdf=False)
