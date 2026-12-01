"""Same calculation as padash-peptid-mes-5040-19aban (its builder.compute);
the slot tables are saved under this reward's own outputs/."""

import os

from .requirements import source

_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs", "_tables")


def build(raw_paths, slot_jdt):
    report = source("builder").compute(raw_paths, slot_jdt)
    os.makedirs(_OUTPUT_DIR, exist_ok=True)
    report["table"].to_csv(os.path.join(_OUTPUT_DIR, f"{slot_jdt.strftime('%Y_%m_%d_%H%M')}.csv"),
                           index=False, encoding="utf-8-sig")
    return report
