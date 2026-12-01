"""
Runs one reward folder's full pipeline (context -> download -> build ->
render), independently of every other reward. This is the generic engine -
adding a reward means adding a `Rewards/{id}/` folder, never touching this
file (user decision 1405/06/24).

Each due reward runs in its OWN thread (see main.tick()), so one reward's
slow download or bug can never delay or crash another reward's slot. The
rendered output is handed to Senders.sender_thread.submit() - NOT sent
directly - because the sender's underlying engine (a single Playwright
browser session, see Senders/send_message.py) may only ever be driven from
one specific thread; a dedicated thread there drains a shared queue instead.

Reward folder contract (`Rewards/{reward_id}/`):
    schedule.csv    - columns: days,times (see core/scheduling.py for the
                       mini-language). No reward_id column - the folder
                       itself is the scope.
    requirements.py - get_requirements(slot_jdt) -> [
                           {"downloader": "HK.SCL", "period_start": jdt, "period_end": jdt},
                           ...
                       ]
                       downloader is a dotted API_Downloader path.
    builder.py       - build(raw_paths, slot_jdt) -> report
                       raw_paths: {downloader_name: csv_path, ...}, one
                       entry per requirement. `report` is this reward's own
                       business - the runner never looks inside it.
    render.py        - render(report, reward_id, slot) -> list[Senders.message.OutboundMessage]

See Rewards/TEMPLATE/ for a fully-commented starting point.
"""

import csv
import importlib
import logging
import os

from core import context as ctx, scheduling, slot_log, live_state, manual_rewards
from core.errors import RewardConfigError
from core.reward_helpers import norm_name
from Rewards import _invoices as invoices
from Senders import sender_thread

logger = logging.getLogger("core.reward_runner")

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REWARDS_ROOT = os.path.join(_PROJECT_ROOT, "Rewards")


def _write_message_audit(reward_id, slot_jdt, messages):
    """Persists every OutboundMessage's full 7 fields (see Senders/message.py)
    to Rewards/{reward_id}/outputs/messages_{slot label}.csv, right after
    render() produces them - before sender_thread.submit() hands them off,
    which only keeps contact/image/caption (see sender_thread._to_rendered)
    and discards reward_id/slot/panel_user_id/chat_user_id forever. Pure
    audit trail: nothing reads this file today (the sender still gets the
    in-memory list unchanged, right below); this only exists so those 4
    fields aren't lost irrecoverably if the process crashes before/during
    sending. Naming mirrors builder.py's own outputs/{slot label}.csv
    convention, with a "messages_" prefix so the two never collide."""
    if not messages:
        return
    output_dir = os.path.join(REWARDS_ROOT, reward_id, "outputs")
    os.makedirs(output_dir, exist_ok=True)
    slot_label = slot_jdt.strftime("%Y_%m_%d_%H%M")
    path = os.path.join(output_dir, f"messages_{slot_label}.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["reward_id", "slot", "panel_user_id", "chat_user_id", "contact", "text", "image"])
        for m in messages:
            writer.writerow([m.reward_id, m.slot, m.panel_user_id, m.chat_user_id, m.contact, m.text, m.image])


def load_schedule(reward_id):
    """Renamed from _load_schedule (1405/06/26) - now also called by
    ui/services/dashboard_state.py to build the dashboard's "upcoming slots" list across
    all active rewards, not just internally by due_reward_ids() below."""
    path = os.path.join(REWARDS_ROOT, reward_id, "schedule.csv")
    if not os.path.exists(path):
        raise RewardConfigError(f"schedule.csv not found for reward '{reward_id}' (expected {path})")
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for row_number, row in enumerate(rows, start=2):
        row["reward_id"] = reward_id  # core.scheduling filters rows by this key
        # Validate each row at load time so a malformed schedule is isolated
        # to its own reward and never takes down the dashboard aggregation.
        if not row.get("days", "").strip():
            raise RewardConfigError(
                f"empty 'days' field in {path} at CSV row {row_number}"
            )
        try:
            scheduling.expand_times(row.get("times", ""))
        except RewardConfigError as exc:
            raise RewardConfigError(
                f"invalid schedule in {path} at CSV row {row_number}: {exc}"
            ) from exc
    return rows


def schedule_for_reward(row, now_j):
    if "manual_settings" in row:
        return manual_rewards.schedule_rows(row, now_j)
    return load_schedule(row["id"])


def is_finished(row, now_j, attempted):
    """Past the last day, or every slot on the last day has been consumed."""
    try:
        end = ctx.parse_jalali_date(row["valid_to"])
        today = ctx.start_of_day(now_j)
        if today != end:
            return today > end
        campaign = {**row, "reward_id": row["id"]}
        slots = scheduling.slots_for_day(campaign, schedule_for_reward(row, now_j), now_j)
        return set(slots).issubset(attempted.get(row["id"], ()))
    except (ValueError, RewardConfigError):
        return False


def due_reward_ids(reward_rows, now_j, already_run=None):
    """
    reward_rows: active (enabled=1) rows from config/rewards.csv - each
    needs "id", "valid_from", "valid_to".

    Returns [(reward_id, slot), ...] due right now. Every slot that was
    missed (catch-up-once) is recorded as "skipped" here, never replayed.
    A reward with a missing/broken schedule.csv is logged loudly and
    skipped for this tick - never crashes the loop.

    A due slot is marked "running" right here, before being handed back to
    tick.py to spawn its thread (not inside run_reward() itself) - closes a
    race where two consecutive ticks (~2s apart) could both see the same
    slot as not-yet-attempted if the first tick's spawned thread hadn't
    reached its own "running" write yet, causing the same slot to run (and
    send) twice (1405/07/20 incident, padash-supervisor-hamkadeh-goroh1).
    """
    if already_run is None:
        already_run = slot_log.load_today(now_j)
    due = []
    for row in reward_rows:
        reward_id = row["id"]
        campaign = {**row, "reward_id": reward_id}
        try:
            if not scheduling.is_campaign_active(campaign, now_j):
                continue
            schedule_rows = schedule_for_reward(row, now_j)
            slot, missed = scheduling.due_slot_and_missed(
                campaign, schedule_rows, now_j, already_run.get(reward_id, set())
            )
        except RewardConfigError as e:
            logger.error("'%s': %s", reward_id, e)
            continue

        for missed_slot in missed:
            slot_log.record(reward_id, missed_slot, now_j, "skipped", "missed - catch-up-once")

        if slot:
            slot_log.record(reward_id, slot, now_j, "running")
            due.append((reward_id, slot))
    return due


def _download(requirement, reward_id):
    name = requirement["downloader"]
    live_state.start_download(name, reward_id)
    try:
        downloader = importlib.import_module(f"API_Downloader.{name}")
        return downloader.fetch(None, requirement["period_start"], requirement["period_end"])
    finally:
        live_state.finish_download(name)


def _verified_messages(messages, raw_paths, company_name, reward_id, slot_jdt):
    if all(message.report_destination for message in messages):
        return messages
    company = {"5040": "54", "۵۰۴۰": "54", "همکده": "HK"}.get(company_name)
    if company is None:
        raise RewardConfigError(f"Unknown company for personal reward recipients: {company_name!r}")
    source = invoices.SELLERS[company]
    path = raw_paths.get(source)
    if path is None:
        start = slot_jdt.replace(hour=0, minute=0, second=0, microsecond=0)
        path = _download(invoices.seller_requirement(company, start, slot_jdt), reward_id)
    roster = invoices.load_sellers(path, company)
    allowed = set(invoices.sales_experts(roster, company)["seller"].map(norm_name))
    verified = [
        message for message in messages
        if message.report_destination or norm_name(message.panel_user_id) in allowed
    ]
    if len(verified) != len(messages):
        logger.warning("'%s': excluded %d messages without a verified sales recipient",
                       reward_id, len(messages) - len(verified))
    return verified


def run_reward(reward_id, slot, now_j, company_name=None, manual_settings=None):
    """
    Runs reward_id's full pipeline for `slot`. Must never raise - a bug in
    one reward's folder must never take down the tick loop or any other
    reward's thread (call this inside its own threading.Thread, see
    main.tick()).
    """
    slot_jdt = scheduling.slot_to_jdatetime(now_j, slot)
    # "running" already recorded by due_reward_ids() before this thread was spawned.
    live_state.start_reward(reward_id)
    logger.info("'%s' slot %s: starting", reward_id, slot)

    try:
        if manual_settings is None:
            requirements_mod = importlib.import_module(f"Rewards.{reward_id}.requirements")
            builder_mod = importlib.import_module(f"Rewards.{reward_id}.builder")
            render_mod = importlib.import_module(f"Rewards.{reward_id}.render")
            requirements = requirements_mod.get_requirements(slot_jdt)
        else:
            requirements = manual_rewards.requirements(manual_settings, slot_jdt)

        raw_paths = {}
        for req in requirements:
            downloader_name = req["downloader"]
            raw_paths[downloader_name] = _download(req, reward_id)

        if manual_settings is None:
            report = builder_mod.build(raw_paths, slot_jdt)
            rendered = render_mod.render(report, reward_id, slot)
        else:
            rendered = manual_rewards.messages(manual_settings, raw_paths, reward_id, slot, slot_jdt)
        messages = _verified_messages(rendered, raw_paths, company_name, reward_id, slot_jdt)
        _write_message_audit(reward_id, slot_jdt, messages)
        if manual_settings is not None:
            sender_thread.submit(messages, require_persistence=True)

    except Exception as e:
        logger.exception("'%s' slot %s: failed", reward_id, slot)
        slot_log.record(reward_id, slot, now_j, "failed", f"{type(e).__name__}: {e}")
        return
    finally:
        live_state.finish_reward(reward_id)

    slot_log.record(reward_id, slot, now_j, "done", f"{len(messages)} message(s)")
    logger.info("'%s' slot %s: done, %d message(s) queued for sending", reward_id, slot, len(messages))
    if manual_settings is None:
        sender_thread.submit(messages)
