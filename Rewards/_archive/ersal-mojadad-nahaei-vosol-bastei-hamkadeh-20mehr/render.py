"""
ersal-mojadad-nahaei-vosol-bastei-hamkadeh-20mehr/render.py

Exactly the source reward's personal final messages for 16:05 (same
contact/text, no image) - without its channel report, which was already
sent by gozaresh-nahaei-padash-vosol-bastei-hamkadeh-20mehr.
"""

import importlib

from Senders.message import OutboundMessage

from .builder import SOURCE_REWARD


def render(report, reward_id, slot):
    src = importlib.import_module(f"Rewards.{SOURCE_REWARD}.render")
    return [
        OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=row["کارشناس"],
                        chat_user_id="", contact=row["کارشناس"], text=src._final_text(row))
        for _, row in report["table"].iterrows()
    ]
