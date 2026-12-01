"""
gozaresh-nahaei-padash-vosol-bastei-hamkadeh-20mehr/render.py

Only the channel PDF (every prized کارشناس) to the source reward's
CHANNEL_RECIPIENTS - no personal messages (those go out from the source
reward's own 16:05 batch).
"""

import importlib

from Senders.message import OutboundMessage

from .builder import SOURCE_REWARD


def render(report, reward_id, slot):
    src = importlib.import_module(f"Rewards.{SOURCE_REWARD}.render")
    pdf_path = src.build_channel_pdf(report)
    caption = src._caption(report)
    return [
        OutboundMessage(reward_id=reward_id, slot=slot, panel_user_id=name,
                        chat_user_id="", contact=name, text=caption, image=pdf_path)
        for name in src.CHANNEL_RECIPIENTS
    ]
