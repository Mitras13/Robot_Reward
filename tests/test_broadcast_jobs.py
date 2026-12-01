from datetime import timedelta
import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from core import broadcast_jobs as jobs
from Senders import sender_thread, payamresan
from Senders.message import OutboundMessage


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs, 'DB_PATH', tmp_path/'jobs.db')
    monkeypatch.setattr(jobs, '_recovered', True)
    monkeypatch.setattr(jobs, 'audience', lambda co: {'recipients':['Ali','Sara'], 'count':2, 'source':'current.csv'})
    return {'title':'Announcement','text':'Hello team','company':'54','version':'2',
            'action':'now','request_key':'test-request-123456','source':'current.csv'}


def test_idempotent_save_freezes_recipients(store, monkeypatch):
    first = jobs.create(store)
    monkeypatch.setattr(jobs, 'audience', lambda co: {'recipients':['Other'], 'source':'new.csv'})
    assert jobs.create(store)['id'] == first['id']
    assert first['recipient_count'] == 2
    assert len(jobs.list_jobs()) == 1


@pytest.mark.parametrize('change',[{'text':''},{'version':'4'},{'source':'old.csv'},{'action':'schedule','due':'1400/01/01 10:00'},{'action':'schedule','due':'1405/13/01 10:00'},{'request_key':''}])
def test_invalid_jobs_never_enter_queue(store, change):
    with pytest.raises(ValueError):
        jobs.create({**store,**change})
    assert jobs.list_jobs() == []


def test_dispatch_once_with_pinned_version(store, monkeypatch):
    job = jobs.create(store)
    submitted = []
    def submit(messages, require_persistence, before_enqueue):
        assert require_persistence
        before_enqueue()
        submitted.extend(messages)
    monkeypatch.setattr(sender_thread, 'submit', submit)
    jobs.dispatch_due(); jobs.dispatch_due()
    assert len(submitted) == 2
    assert all(m.sender_version == '2' and m.broadcast_id == job['id'] for m in submitted)
    assert jobs.list_jobs()[0]['status'] == 'queued'


def test_future_draft_and_cancel_do_not_send(store, monkeypatch):
    submitted = Mock()
    monkeypatch.setattr(sender_thread, 'submit', submitted)
    future = jobs.now()+timedelta(days=1)
    import jdatetime
    due = jdatetime.datetime.fromgregorian(datetime=future.replace(tzinfo=None)).strftime('%Y/%m/%d %H:%M')
    scheduled = jobs.create({**store,'action':'schedule','due':due})
    jobs.create({**store,'action':'draft','request_key':'draft-request-12345'})
    jobs.dispatch_due()
    submitted.assert_not_called()
    jobs.action(scheduled['id'],'cancel')
    assert any(j['status']=='cancelled' for j in jobs.list_jobs())


def test_persistence_failure_is_visible(store, monkeypatch):
    jobs.create(store)
    monkeypatch.setattr(sender_thread,'submit',Mock(side_effect=OSError('disk full')))
    jobs.dispatch_due()
    assert jobs.list_jobs()[0]['status']=='failed'


def test_expired_job_does_not_send(store, monkeypatch):
    job = jobs.create(store)
    with jobs.connect() as conn:
        conn.execute('UPDATE jobs SET due=? WHERE id=?',((jobs.now()-timedelta(days=2)).isoformat(),job['id']))
    submitted = Mock()
    monkeypatch.setattr(sender_thread,'submit',submitted)
    jobs.dispatch_due()
    submitted.assert_not_called()
    assert jobs.list_jobs()[0]['status']=='expired'


def test_crash_before_persist_is_recoverable(store, monkeypatch, tmp_path):
    job = jobs.create(store)
    jobs.update(job['id'],'dispatching')
    monkeypatch.setattr(sender_thread,'OUTBOX_PENDING_DIR',str(tmp_path/'pending'))
    jobs.recover_dispatches()
    assert jobs.list_jobs()[0]['status']=='scheduled'


def test_outbox_keeps_version_and_broadcast_identity(store, tmp_path, monkeypatch):
    import queue
    monkeypatch.setattr(sender_thread,'OUTBOX_PENDING_DIR',str(tmp_path/'pending'))
    monkeypatch.setattr(sender_thread,'_queue',queue.Queue())
    messages = [OutboundMessage('broadcast-abc','00:00','','','Ali','Hi',sender_version='2',broadcast_id='abc')]
    sender_thread.submit(messages,require_persistence=True)
    original,path=sender_thread._queue.get_nowait()
    stored=json.loads(Path(path).read_text(encoding='utf-8'))
    assert stored[0]['sender_version']=='2'
    sender_thread._recover_pending()
    recovered,_=sender_thread._queue.get_nowait()
    assert recovered==original
    assert sender_thread._batch_run_id(recovered)==sender_thread._batch_run_id(original)
    other = [OutboundMessage('broadcast-other','00:00','','','Ali','Hi',sender_version='2',broadcast_id='other')]
    assert sender_thread._batch_run_id(other)!=sender_thread._batch_run_id(original)


def test_audience_filters_and_deduplicates(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs,'ROOT',tmp_path)
    path=tmp_path/'raw_data/SPK/54/roster.csv';path.parent.mkdir(parents=True)
    path.write_text('AAName,supervisor__name\nAli,Boss\nAli,Boss\nTotal,0\nNoTeam,\nTest تست,Boss\nSara,Boss\n',encoding='utf-8-sig')
    assert jobs.audience('54')['recipients']==['Ali','Sara']
    with pytest.raises(ValueError):
        jobs.audience('../HK')


def test_actual_queue_uses_selected_sender_and_records_results(store, monkeypatch, tmp_path):
    from core import runlog
    monkeypatch.setattr(runlog,'RUNS_DIR',str(tmp_path/'runs'))
    job=jobs.create(store)
    messages=[OutboundMessage('broadcast-'+job['id'],'00:00','','','Ali','Hello',sender_version='2',broadcast_id=job['id'])]
    queue=Mock();queue.get.side_effect=[(messages,None),KeyboardInterrupt]
    monkeypatch.setattr(sender_thread,'_queue',queue)
    def send(rendered,run_id,on_result,sender_version):
        assert sender_version=='2'
        on_result({'contact':'Ali','resume_key':'key','ok':True})
    monkeypatch.setattr(payamresan,'send',send)
    monkeypatch.setattr(payamresan,'current_sender_version',lambda:'3')
    with pytest.raises(KeyboardInterrupt):
        sender_thread._drain_loop()
    assert jobs.list_jobs()[0]['status']=='completed'
    assert jobs.list_jobs()[0]['ok']==1
