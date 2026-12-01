import csv
import io
import threading
from unittest.mock import Mock

import jdatetime
import pytest
from ui import create_app
from ui import security


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(security, 'AUTH_FILE', tmp_path/'admin.json')
    app = create_app({}, threading.Lock())
    app.config['TESTING'] = True
    app.config['REWARD_DRAFT_DB'] = tmp_path/'reward_drafts.sqlite3'
    return app


def csrf(client):
    client.get('/login')
    with client.session_transaction() as s:
        return s['csrf']


def register(client):
    return client.post('/login', data={'csrf': csrf(client), 'username': 'admin', 'password': 'a strong test password'})


def csv_upload(rows, name):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return io.BytesIO(stream.getvalue().encode('utf-8-sig')), name


@pytest.mark.parametrize('company', ['54', 'HK'])
def test_manual_reward_draft_round_trip(app, company, monkeypatch, tmp_path):
    from Rewards import _invoices
    from ui import security

    client = app.test_client()
    register(client)
    token = csrf(client)
    index = '/settings/reward-drafts'
    draft = {
        'csrf': token, 'name': 'پاداش آزمایشی', 'company': company,
        'kind': 'manual', 'basis': 'collection', 'audience': 'eligible',
        'from': '۱۴۰۵/۰۹/۰۹', 'to': '1405/09/09', 'metric': 'invoice',
        'payout': 'per_unit', 'rate': '1000',
    }
    assert client.post(index, data={**draft, 'metric': 'coefficient'}).status_code == 400
    created = client.post(index, data=draft)
    assert created.status_code == 303
    assert 'draft=1' in created.location
    page = client.get(created.location)
    assert page.status_code == 200
    assert '/campaigns/' not in page.text
    assert client.post(index + '/1', data={**draft, 'rate': '2000'}).status_code == 303

    columns = _invoices._COLS[company]
    invoice = {
        'سریال فاکتور': '1', 'نوع پرداخت': 'آنلاین', 'وضعیت مالی': columns['approved'],
        'وضعیت فاکتور': '', 'نوع ثبت فاکتور': 'دستی', 'ثبت کننده': 'کارشناس الف',
        'تاریخ پرداخت': '1405/09/09 12:00', columns['card_time']: '',
        columns['supervisor']: 'سوپروایزر فاکتور', columns['sarparast']: '', 'مبلغ فاکتور': '100000',
    }
    if columns['fallback_time']:
        invoice[columns['fallback_time']] = ''
    roster_columns = _invoices._SELLER_COLS[company]
    seller = {column: '' for column in roster_columns.values() if column}
    seller[roster_columns['name']] = 'کارشناس الف'
    seller[roster_columns['label']] = 'VIP'
    seller[roster_columns['sarparast']] = 'سرپرست فهرست'
    cartable = {**invoice, 'سریال فاکتور': '2', 'نوع ثبت فاکتور': 'کارتابلی'}

    def preview(rows):
        return client.post(index + '/1/preview', data={
            'csrf': token, 'invoices': csv_upload(rows, 'invoices.csv'),
            'roster': csv_upload([seller], 'roster.csv'),
        })

    response = preview([invoice, invoice, cartable])
    assert response.status_code == 200
    assert 'مبلغ پاداش شما 2,000 تومان است.' in response.text
    assert 'سوپروایزر فاکتور' in response.text and 'سرپرست فهرست' in response.text
    assert preview([invoice, {**invoice, 'مبلغ فاکتور': '50000'}]).status_code == 400
    assert preview([{**invoice, 'سریال فاکتور': ''}]).status_code == 400
    app.config['MAX_CONTENT_LENGTH'] = 1024
    assert preview([invoice, invoice, cartable]).status_code == 200
    monkeypatch.setattr(security, 'PREVIEW_UPLOAD_LIMIT', 1024)
    assert preview([invoice, invoice, cartable]).status_code == 413

    from core import manual_rewards, reward_runner

    settings = manual_rewards.list_rewards(app.config['REWARD_DRAFT_DB'])[0]['manual_settings']
    invoice_file, roster_file = tmp_path / 'invoices.csv', tmp_path / 'roster.csv'
    invoice_file.write_bytes(csv_upload([invoice, cartable], 'invoices.csv')[0].getvalue())
    roster_file.write_bytes(csv_upload([seller], 'roster.csv')[0].getvalue())
    raw_files = {_invoices.INVOICES[company]: invoice_file, _invoices.SELLERS[company]: roster_file}

    submit = Mock()
    monkeypatch.setattr(reward_runner, '_download', lambda requirement, reward_id: raw_files[requirement['downloader']])
    monkeypatch.setattr(reward_runner, '_write_message_audit', Mock())
    monkeypatch.setattr(reward_runner.slot_log, 'record', Mock())
    monkeypatch.setattr(reward_runner.sender_thread, 'submit', submit)
    company_name = '5040' if company == '54' else 'همکده'
    reward_runner.run_reward('manual-reward-1', '13:00', jdatetime.datetime(1405, 9, 9, 13),
                             company_name, settings)
    submit.assert_called_once()
    message, = submit.call_args.args[0]
    assert message.contact == 'کارشناس الف'
    assert '2,000' in message.text
    assert submit.call_args.kwargs == {'require_persistence': True}


def test_manual_reward_schedule_appears_and_uses_existing_runner(app, monkeypatch):
    import tick
    from core import manual_rewards, reward_runner

    client = app.test_client()
    register(client)
    now = jdatetime.datetime(1405, 9, 10, 10)
    monkeypatch.setattr(manual_rewards, 'tehran_now', lambda: now)
    monkeypatch.setattr(manual_rewards, 'DATABASE', app.config['REWARD_DRAFT_DB'])
    monkeypatch.setattr(tick, 'load_rewards', lambda: [])
    attempts = set()
    monkeypatch.setattr(reward_runner.slot_log, 'load_today', lambda date: {'manual-reward-1': attempts})
    monkeypatch.setattr(reward_runner.slot_log, 'record',
                        lambda reward, slot, date, status, detail='': attempts.add(slot))
    run = Mock()
    monkeypatch.setattr(tick.threading, 'Thread', lambda *, target, args, **kwargs: Mock(start=lambda: target(*args)))
    monkeypatch.setattr(reward_runner, 'run_reward', run)

    draft = {
        'csrf': csrf(client), 'name': 'پاداش زمان‌دار', 'company': '54',
        'kind': 'both', 'basis': 'collection', 'audience': 'eligible',
        'from': '1405/09/09', 'to': '1405/09/10', 'metric': 'invoice',
        'payout': 'fixed', 'rate': '1000',
    }
    index = '/settings/reward-drafts'
    assert client.post(index, data=draft).status_code == 303
    rows = client.get('/api/state').json['reward_status']
    assert rows[0]['draft_id'] == 1 and not rows[0]['enabled']
    assert 'بازهٔ ارسال تعیین نشده' in client.get('/settings').text
    assert client.post(index + '/1', data={**draft, 'enabled': '1'}).status_code == 400
    schedule = {**draft, 'enabled': '1', 'send_from': '۱۴۰۵/۰۹/۱۰',
                'send_to': '1405/09/12', 'times': '09:00، ۱۱:۰۰'}
    assert client.post(index + '/1', data=schedule).status_code == 303
    reward, = client.get('/api/state').json['reward_status']
    assert reward['enabled'] and reward['send_to'] == '1405/09/12'
    assert [slot['slot'] for slot in reward['upcoming']] == ['11:00']
    tick.tick()
    run.assert_not_called()
    now = now.replace(hour=11)
    tick.tick()
    tick.tick()
    run.assert_called_once()
    assert run.call_args.args[:4] == ('manual-reward-1', '11:00', now, '5040')
    assert run.call_args.args[4]['from'] == '1405/09/09'
    now = now.replace(day=12, hour=11)
    attempts.update(('09:00', '11:00'))
    assert tick.tick() == []
    state = client.get('/api/state').json
    assert state['active_count'] == 0
    assert state['reward_status'][0]['finished'] and not state['reward_status'][0]['enabled']
    assert 'پایان‌یافته' in client.get('/settings').text
    assert client.post(index + '/1', data={**schedule, 'enabled': ''}).status_code == 303
    assert tick.tick() == []


def test_manual_report_schedule_queues_selected_files_without_personal_messages(app, monkeypatch, tmp_path):
    from openpyxl import load_workbook
    from core import manual_rewards, reward_runner
    from Rewards import _manual_reward_report
    from Senders import payamresan
    from ui.services import reward_draft_rules

    client = app.test_client()
    register(client)
    now = jdatetime.datetime(1405, 9, 10, 10)
    monkeypatch.setattr(manual_rewards, 'tehran_now', lambda: now)
    monkeypatch.setattr(payamresan, '_load_chat_directory', lambda: {'میترا سرخوش': 'msarkhosh'})
    draft = {
        'csrf': csrf(client), 'name': 'پاداش گزارش آزمایشی', 'company': '54',
        'kind': 'both', 'basis': 'collection', 'audience': 'custom',
        'message_people': 'میترا سرخوش', 'metric': 'invoice',
        'from': '1405/09/09', 'to': '1405/09/10',
        'payout': 'report', 'send_mode': 'report', 'report_formats': ['xlsx', 'pdf'],
        'report_recipients': 'میترا سرخوش',
        'enabled': '1', 'send_from': '1405/09/10', 'send_to': '1405/09/10', 'times': '11:00',
    }
    index = '/settings/reward-drafts'
    assert client.post(index, data={**draft, 'report_formats': []}).status_code == 400
    assert client.post(index, data={**draft, 'report_recipients': 'نام نامعتبر'}).status_code == 400
    assert client.post(index, data={**draft, 'report_recipients': ['میترا سرخوش', '@msarkhosh']}).status_code == 303
    page = client.get('/settings?draft=1')
    assert 'name="report_recipients"' in page.text and 'میترا سرخوش' in page.text
    assert 'list="report-contact-names"' in page.text
    assert 'type="file"' not in page.text
    settings = manual_rewards.list_rewards(app.config['REWARD_DRAFT_DB'])[0]['manual_settings']
    assert settings['audience'] == 'eligible' and settings['message_people'] == []
    assert settings['report_recipients'] == [['میترا سرخوش', 'msarkhosh']]

    calculation = Mock(return_value=[{
        'rank': 1, 'person': 'کارشناس الف', 'count': 4, 'score': 4,
        'commission': None, 'amount': 0, 'message': 'این پیام شخصی نباید وارد صف شود',
        'supervisor': 'سوپروایزر الف', 'sarparast': 'سرپرست ب',
    }])
    monkeypatch.setattr(reward_draft_rules, 'preview', calculation)
    monkeypatch.setattr(_manual_reward_report, 'OUTPUTS', tmp_path)
    monkeypatch.setattr(_manual_reward_report, '_write_pdf', Mock())
    monkeypatch.setattr(reward_runner, '_download', Mock(return_value='csv-path'))
    monkeypatch.setattr(reward_runner, '_write_message_audit', Mock())
    monkeypatch.setattr(reward_runner.slot_log, 'record', Mock())
    enqueue = Mock()
    monkeypatch.setattr(reward_runner.sender_thread, 'submit', enqueue)
    reward_runner.run_reward('manual-reward-1', '11:00', now.replace(hour=11), '5040', settings)
    enqueue.assert_called_once()
    pdf, xlsx = enqueue.call_args.args[0]
    assert all(m.report_destination and m.chat_user_id == 'msarkhosh' for m in (pdf, xlsx))
    assert pdf.image.endswith('.pdf') and xlsx.image.endswith('.xlsx')
    _manual_reward_report._write_pdf.assert_called_once()
    _, _, _, headers, rows, _ = _manual_reward_report._write_pdf.call_args.args
    assert headers[2:4] == ['سوپروایزر', 'سرپرست']
    assert rows[0][2:4] == ['سوپروایزر الف', 'سرپرست ب']
    workbook = load_workbook(xlsx.image, read_only=True)
    try:
        assert any(row[:5] == (1, 'کارشناس الف', 'سوپروایزر الف', 'سرپرست ب', 4) and row[-1] == 0
                   for row in workbook.active.values)
    finally:
        workbook.close()

    now = now.replace(hour=12)
    monkeypatch.setattr(reward_runner.slot_log, 'load_today', lambda date: {'manual-reward-1': {'11:00'}})
    editor = client.get('/settings?draft=1')
    assert 'نوبت قبلی پایان یافته است' in editor.text
    assert 'value="draft">ذخیره بدون ارسال' in editor.text
    rejected = client.post(index + '/1', data=draft)
    assert rejected.status_code == 400
    assert 'تغییرات ذخیره نشد' in rejected.text and 'گذشته است' in rejected.text
    saved = client.post(index + '/1', data={
        **draft, 'save_action': 'draft', 'report_formats': ['xlsx'], 'report_recipients': '',
    })
    assert saved.status_code == 303
    assert 'تغییرات ذخیره شد' in client.get(saved.location).text
    stored = manual_rewards.list_rewards(app.config['REWARD_DRAFT_DB'])[0]['manual_settings']
    assert not stored['enabled'] and stored['report_formats'] == ['xlsx'] and not stored['report_recipients']
    revised = client.post(index + '/1', data={
        **draft, 'save_action': 'activate', 'times': '۱۳:۰۵؛ ۱۴:۱۰، ', 'report_formats': ['xlsx'],
    })
    assert revised.status_code == 303
    stored = manual_rewards.list_rewards(app.config['REWARD_DRAFT_DB'])[0]['manual_settings']
    assert stored['enabled'] and stored['times'] == ['13:05', '14:10']
    assert stored['report_recipients'] == [['میترا سرخوش', 'msarkhosh']]
    active, = manual_rewards.list_rewards(app.config['REWARD_DRAFT_DB'])
    at_slot = now.replace(hour=13, minute=5)
    assert reward_runner.due_reward_ids([active], at_slot, {'manual-reward-1': {'11:00'}}) == [
        ('manual-reward-1', '13:05')
    ]


def test_5040_product_rates_accept_invoice_codes_and_use_complete_packs(app):
    from Rewards import _invoices

    client = app.test_client()
    register(client)
    draft = {
        'csrf': csrf(client), 'name': 'پاداش محصولات', 'company': '54',
        'kind': 'cartable', 'basis': 'collection', 'audience': 'eligible',
        'from': '1405/09/09', 'to': '1405/09/09', 'metric': 'product',
        'product_count': 'quantity', 'payout': 'item_rates',
    }
    rates = '\t\\\n'.join((
        '9370001(1) | 1 | 100000', '9370995(1) | 1 | 100000',
        '9370994(2) | 2 | 150000', '۹۳۷۰۹۹۸(۲) | ۲ | ۱۵۰٬۰۰۰',
    ))
    index = '/settings/reward-drafts'
    assert client.post(index, data={**draft, 'item_rules': rates, 'rates_entry': 'paste'}).status_code == 303
    edit_page = client.get('/settings?draft=1')
    assert 'name="product_code" dir="ltr" placeholder="9370998" value="9370998"' in edit_page.text

    table = {
        'rates_entry': 'rows',
        'product_code': ['9370001(1)', '9370995(1)', '9370994(2)', '9370998(2)'],
        'pack_size': ['1', '1', '2', '2'],
        'pack_amount': ['100000', '100000', '150000', '150000'],
    }
    duplicate = {**table, 'product_code': ['9370001', '9370001(2)', '9370994', '9370998']}
    error = client.post(index + '/1', data={**draft, **duplicate})
    assert error.status_code == 400
    assert 'ردیف 2' in error.text and 'تکراری' in error.text
    assert client.post(index + '/1', data={**draft, **table}).status_code == 303
    assert client.post(index, data={
        **draft, 'payout': 'fixed', 'rate': '1',
        'codes': '\t\\\n'.join(table['product_code']),
    }).status_code == 303

    invoice = {
        'سریال فاکتور': '1', 'نوع پرداخت': 'آنلاین', 'وضعیت مالی': 'تایید مالی',
        'وضعیت فاکتور': '', 'نوع ثبت فاکتور': 'کارتابلی', 'ثبت کننده': 'کارشناس الف',
        'تاریخ پرداخت': '1405/09/09 12:00', 'تاریخ ثبت اطلاعات پرداختی': '',
        'سوپروایزران سازنده فاکتور': '', 'سرپرست سازنده فاکتور': '',
        'تاریخ وضعیت مالی': '', 'مبلغ فاکتور': '100000',
        'کد محصولات': '9370001(1),9370995(1),9370994(2),9370998(2)',
    }
    seller = {column: '' for column in _invoices._SELLER_COLS['54'].values() if column}
    seller['نام فروشنده'] = 'کارشناس الف'
    response = client.post(index + '/1/preview', data={
        'csrf': draft['csrf'], 'invoices': csv_upload([invoice], 'invoices.csv'),
        'roster': csv_upload([seller], 'roster.csv'),
    })
    assert response.status_code == 200
    assert 'مبلغ پاداش شما 500,000 تومان است.' in response.text
    assert 'بستهٔ کامل' in response.text


def test_every_panel_requires_login(app):
    client = app.test_client()
    for path in ('/', '/rewards', '/hub', '/settings', '/broadcasts', '/database', '/adcost', '/database/panel/', '/account'):
        assert client.get(path).status_code == 302
    for path in ('/api/state', '/api/rewards', '/api/broadcast-jobs', '/api/broadcast-audience/54', '/database/panel/api/state'):
        assert client.get(path).status_code == 401


def test_setup_csrf_password_and_logout(app):
    client = app.test_client()
    assert client.post('/login', data={'username': 'admin', 'password': '123'}).status_code == 403
    assert register(client).status_code == 302
    assert 'a strong test password' not in security.AUTH_FILE.read_text()
    for path in ('/hub', '/', '/settings', '/broadcasts', '/database', '/account', '/database/panel/', '/database/panel/app.js'):
        assert client.get(path).status_code == 200, path
    assert client.post('/api/rewards', json={'rows': []}).status_code == 403
    assert client.post('/api/broadcast-jobs', json={}).status_code == 403
    with client.session_transaction() as s:
        token = s['csrf']
    assert client.post('/logout', data={'csrf': token}, headers={'Origin': 'http://evil.example'}).status_code == 403
    assert client.post('/logout', data={'csrf': token}).status_code == 302
    assert client.get('/api/state').status_code == 401


def test_setup_accepts_eight_character_password(app):
    client = app.test_client()
    token = csrf(client)
    assert client.post('/login', data={
        'csrf': token, 'username': 'admin', 'password': '1234567',
    }).status_code == 200
    assert client.post('/login', data={
        'csrf': token, 'username': 'admin', 'password': '12345678',
    }).status_code == 302


def test_change_password_revokes_other_sessions(app):
    first, second = app.test_client(), app.test_client()
    register(first)
    first.get('/account')
    second.post('/login', data={'csrf': csrf(second), 'username': 'admin', 'password': 'a strong test password'})
    with first.session_transaction() as s:
        token = s['csrf']
    first.post('/account', data={'csrf': token, 'current': 'a strong test password', 'password': 'another strong password'})
    assert second.get('/api/state').status_code == 401


def test_login_throttle_and_host_check(app):
    client = app.test_client()
    register(client)
    with client.session_transaction() as s:
        s.clear()
    token = csrf(client)
    for _ in range(8):
        assert client.post('/login', data={'csrf': token, 'username': 'admin', 'password': 'wrong'}).status_code == 200
    assert client.post('/login', data={'csrf': token, 'username': 'admin', 'password': 'wrong'}).status_code == 429
    assert client.get('/login', headers={'Host': 'evil.example'}).status_code == 403


def test_adcost_error_and_filter_validation(app, monkeypatch):
    from ui.services import adcost_state
    monkeypatch.setattr(adcost_state, 'snapshot', lambda f: {'connected': False, 'error': 'SQL unavailable'})
    client = app.test_client()
    register(client)
    assert b'SQL unavailable' in client.get('/adcost').data
    assert client.get('/adcost?from=invalid').status_code == 200


def test_database_bridge_routes(app, monkeypatch):
    from ui.services import database_bridge
    monkeypatch.setattr(database_bridge, 'call', lambda action, value: {'action': action})
    client = app.test_client()
    register(client)
    client.get('/database')
    token = client.get('/database/panel/api/session').json['csrf']
    assert client.post('/database/panel/api/run', json={}, headers={'X-Admin-CSRF': token}).json == {'action': 'run'}
    assert client.get('/database/panel/api/run').status_code == 404
