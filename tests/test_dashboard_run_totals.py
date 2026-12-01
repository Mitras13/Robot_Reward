from collections import defaultdict, deque

import jdatetime

from core import runlog
from ui.services import dashboard_state


def test_daily_totals_count_latest_outcome_and_exclude_resume_skips(tmp_path, monkeypatch):
    monkeypatch.setattr(runlog, "RUNS_DIR", str(tmp_path))
    monkeypatch.setattr(runlog, "_current", {})
    monkeypatch.setattr(runlog, "_recent", defaultdict(deque))
    date = jdatetime.datetime(1405, 9, 10)
    reward = {"id": "test", "enabled": "1"}
    component, run_id, slot = "sender.v3", "test-run", "10:00"
    monkeypatch.setattr(dashboard_state.slot_log, "today_rows", lambda now: [
        {"reward_id": "test", "slot": slot, "status": "done", "detail": ""}
    ])
    meta = {"reward_id": "test", "slot": slot}
    runlog.start_run(run_id, component, meta=meta, total=5)
    for key, ok in [("0", True), ("1", False), ("2", False)]:
        runlog.log_item(run_id, component, {"resume_key": key, "ok": ok})
    runlog.finish_run(run_id, component)
    runlog.start_run(run_id, component, meta=meta, total=5)
    runlog.log_item(run_id, component, {"resume_key": "0", "ok": True, "skipped": True})
    runlog.log_item(run_id, component, {"resume_key": "1", "ok": True})
    runlog.log_item(run_id, component, {"resume_key": "2", "ok": False})

    summary = runlog.load_run_summary(run_id, component)
    assert summary["finished_at"] is None
    status = dashboard_state._reward_status(reward, date, {}, {("test", slot): summary}, {})
    assert status["today_summary"] == {
        "slots_sent": 1, "total": 3, "ok": 2, "failed": 1, "success_pct": 66.7,
    }
