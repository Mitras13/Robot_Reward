"""Run the scheduled 10 Azar final report and drain only its outbound batch."""

import sys
import threading
from pathlib import Path

import jdatetime

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import logging_setup, reward_runner, runlog, slot_log
from Senders import sender_thread


def main():
    logging_setup.setup(quiet_console=True)
    reward_id = "gozaresh-nahaei-gelodi-5040-9azar"
    slot = "12:00"
    now = jdatetime.datetime.now()
    if (now.year, now.month, now.day) != (1405, 9, 10) or now.hour < 12:
        raise SystemExit("Outside the scheduled report date and time")
    if slot in slot_log.load_today(now).get(reward_id, set()):
        return
    slot_log.record(reward_id, slot, now, "running")
    reward_runner.run_reward(reward_id, slot, now, "5040")
    if sender_thread._queue.qsize() != 1:
        raise SystemExit("The report did not produce an outbound batch")

    messages, pending_path = sender_thread._queue.get_nowait()
    sender_thread._queue.task_done()
    expected = {"p.khazaii", "l.akbarloo", "msarkhosh"}
    if len(messages) != 3 or {message.chat_user_id for message in messages} != expected:
        raise SystemExit("Unexpected final-report recipients")
    run_id = sender_thread._batch_run_id(messages)
    version = sender_thread.payamresan.current_sender_version()
    sender_thread._queue.put((messages, pending_path))
    threading.Thread(target=sender_thread._drain_loop, daemon=True).start()
    sender_thread._queue.join()
    results = runlog.load_items(run_id, f"sender.v{version}")
    if sum(bool(item.get("ok")) for item in results) != len(expected):
        raise SystemExit("The messenger did not accept all three sends")


if __name__ == "__main__":
    main()
