"""Personal status messages for the 1-30 Azar 1405 coefficient competition."""

import importlib

_campaign = importlib.import_module("Rewards.padash-zaribvosoli-hamkadeh-1-30azar.requirements")
CAMPAIGN_START = _campaign.CAMPAIGN_START
CAMPAIGN_END = _campaign.CAMPAIGN_END
period_for_slot = _campaign.period_for_slot


def get_requirements(slot_jdt):
    return _campaign.get_requirements(slot_jdt)
