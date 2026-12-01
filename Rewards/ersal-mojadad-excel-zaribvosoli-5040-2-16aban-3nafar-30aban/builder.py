"""Rebuild the archived competition's ranking from fresh data."""

from Rewards import _final_report_3nafar as final

from .requirements import SOURCE_REWARD


def build(raw_paths, slot_jdt):
    return final.build(SOURCE_REWARD, __file__, raw_paths, slot_jdt)
