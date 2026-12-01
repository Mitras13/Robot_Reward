"""Builds a private copy of the Glodi campaign's final ranking."""

from Rewards import _final_report_3nafar as final

from .requirements import SOURCE_REWARD


def build(raw_paths, slot_jdt):
    return final.build(SOURCE_REWARD, __file__, raw_paths, slot_jdt)
