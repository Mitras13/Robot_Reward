"""Storage and scheduler inputs for rewards defined in the admin panel."""

import json
import sqlite3
from contextlib import closing
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import jdatetime

from Rewards import _invoices as invoices
from Senders.message import OutboundMessage

DATABASE = Path(__file__).resolve().parents[1] / "instance" / "reward_drafts.sqlite3"


def tehran_now():
    return jdatetime.datetime.fromgregorian(
        datetime=datetime.now(ZoneInfo("Asia/Tehran")).replace(tzinfo=None)
    )


def connect(path=None):
    path = Path(path or DATABASE)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS reward_drafts (
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, settings TEXT NOT NULL
    )""")
    return conn


def list_rewards(path=None):
    if not Path(path or DATABASE).is_file():
        return []
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT id,name,settings FROM reward_drafts").fetchall()
    result = []
    for row in rows:
        settings = json.loads(row["settings"])
        settings["report_title"] = row["name"]
        result.append({
            "id": f"manual-reward-{row['id']}", "draft_id": row["id"], "name": row["name"],
            "company": {"54": "5040", "HK": "همکده"}.get(settings.get("company"), ""),
            "level": "کارشناس", "enabled": settings.get("enabled", False),
            "valid_from": settings.get("send_from", ""), "valid_to": settings.get("send_to", ""),
            "manual_settings": settings,
        })
    return result


def schedule_rows(reward, now_j):
    settings = reward["manual_settings"]
    day = now_j.strftime("%Y/%m/%d")
    calculation_start = f"{settings['from']} {settings.get('from_time', '00:00')}"
    times = [slot for slot in settings["times"]
             if f"{day} {slot}" > settings.get("scheduled_at", "")
             and f"{day} {slot}" >= calculation_start]
    return [{"reward_id": reward["id"], "days": "*", "times": "|".join(times)}] if times else []


def requirements(settings, slot_jdt):
    from ui.services.reward_draft_rules import period_bounds

    start, end = period_bounds(settings)
    end = min(end, slot_jdt)
    if end < start:
        return []
    company = settings["company"]
    return [
        invoices.invoice_requirement(company, start, end),
        invoices.seller_requirement(company, start, end),
    ]


def messages(settings, raw_paths, reward_id, slot, slot_jdt):
    from ui.services.reward_draft_rules import preview

    if not raw_paths:
        return []
    company = settings["company"]
    mode = settings.get("send_mode", "personal")
    calculation = {**settings, "audience": "eligible"} if mode == "report" else settings
    result = preview(calculation, raw_paths[invoices.INVOICES[company]],
                     raw_paths[invoices.SELLERS[company]], cutoff=slot_jdt)
    rendered = [
        OutboundMessage(reward_id, slot, row["person"], "", row["person"], row["message"])
        for row in result if mode != "report" and row["message"]
    ]
    if mode != "personal":
        from Rewards import _manual_reward_report
        from ui.services.reward_draft_rules import period_bounds

        start, end = period_bounds(settings)
        rendered.extend(_manual_reward_report.messages(
            settings, result, reward_id, slot, slot_jdt, start, min(end, slot_jdt)
        ))
    occurrence = f"{reward_id}:{slot_jdt.strftime('%Y%m%d%H%M')}"
    return [replace(message, occurrence_id=occurrence) for message in rendered]
