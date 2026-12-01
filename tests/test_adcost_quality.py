from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock
import pytest

from ui.services import adcost_quality as quality, adcost_schedule as schedule


def test_reason_counts_once_per_message_and_can_overlap():
    reasons=quality.summarize_reasons([
        {'Errors':'جمع محصولات (10) ≠ مجموع (20) | هیچ محصولی پیدا نشد | تاریخ نامعتبر','count':3},
        {'Errors':'جمع عاملیت‌ها (10) ≠ مجموع (30)','count':2},
        {'Errors':None,'count':1}])
    counts={row['reason']:row['count'] for row in reasons}
    assert counts['جمع محصول / موضوع']==3
    assert counts['تاریخ گزارش']==3
    assert counts['جمع عاملیت‌ها']==2
    assert counts['علت ثبت‌نشده']==1


def test_valid_and_invalid_jalali_day():
    assert quality.day_value('1405/08/12').strftime('%Y/%m/%d')=='1405/08/12'
    for value in ('1405/13/01','garbage','1405/02/32'):
        with pytest.raises(ValueError):quality.day_value(value)


def test_quality_uses_all_dates_and_ignores_cost_and_status_filters(monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules,'adcost_bot',SimpleNamespace(config=SimpleNamespace(MSG_TABLE='AdCost_TelegramMessages')))
    calls=[]
    answers=iter([
        [{'total_open':9,'day_open':2,'oldest':None,'awaiting_reply':1}],
        [{'Errors':'تاریخ نامعتبر','count':9}],[],[],[],[{'id':1}],
        [{'episodes':15,'baseline':10,'detected_day':3,'resolved_day':2,'tracking_since':'2026-11-03'}]])
    def query(cur,sql,params=()):
        calls.append((sql,params));return next(answers)
    result=quality.snapshot(None,{'quality_day':'1405/08/12','company':'5040','supervisor':'Test',
        'from':'1405/08/01','to':'1405/08/02','status':'loaded','tests':'exclude'},query)
    assert result['total_open']==9 and result['day_open']==2
    assert result['history']['detected_day']==3
    assert 'ReportDate>=?' not in calls[0][0]
    assert calls[0][1][-2:]==['54','Test']
    history_sql,history_params=calls[-1]
    assert 'IsBaseline=0' in history_sql
    assert "ResolutionStatus='loaded'" in history_sql
    assert history_params[1]-history_params[0]==timedelta(days=1)


@pytest.mark.parametrize('change',[{'interval':0},{'interval':13},{'interval':True},{'start':8,'end':7},{'enabled':'yes'},{'start':0,'end':2,'interval':3}])
def test_bad_schedule_never_runs_powershell(monkeypatch,change):
    run=Mock();monkeypatch.setattr(schedule.subprocess,'run',run)
    with pytest.raises(ValueError):schedule.run('Save',{'interval':2,'start':8,'end':22,'enabled':True,**change})
    run.assert_not_called()


def test_schedule_update_uses_fixed_task_script_and_no_command_interpolation(monkeypatch):
    run=Mock(return_value=SimpleNamespace(returncode=0,stdout='{"enabled":true,"interval":2}'))
    monkeypatch.setattr(schedule.subprocess,'run',run)
    result=schedule.run('Save',{'interval':2,'start':0,'end':24,'enabled':True})
    args=run.call_args.args[0]
    assert '-File' in args and '-Command' not in args
    assert args[args.index('-IntervalHours')+1]=='2'
    assert result['interval']==2


def test_schedule_api_requires_auth_and_csrf(tmp_path,monkeypatch):
    import threading
    from ui import create_app,security
    monkeypatch.setattr(security,'AUTH_FILE',tmp_path/'auth.json')
    app=create_app({},threading.Lock());app.config['TESTING']=True
    client=app.test_client()
    assert client.get('/api/adcost/schedule').status_code==401
    assert client.post('/api/adcost/schedule',json={}).status_code==403


def test_history_capture_uses_set_operations_and_baseline_flag():
    from tools.adcost_quality_history import capture
    cur=Mock()
    capture(cur,'2026-11-03 19:00:00',baseline=True)
    assert cur.execute.call_count==4
    insert=cur.execute.call_args
    assert 'NOT EXISTS' in insert.args[0]
    assert insert.args[-1] is True
