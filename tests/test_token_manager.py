import base64
import json
from unittest.mock import Mock
import threading
import time
import pytest
from ui.services import token_manager as tm

TOKEN='verified-test-token-123456'


@pytest.fixture
def local(tmp_path,monkeypatch):
    monkeypatch.setattr(tm,'ROOT',tmp_path/'reward')
    monkeypatch.setattr(tm,'DATABASE_ROOT',tmp_path/'database')
    monkeypatch.setattr(tm,'CHALLENGES',{})
    monkeypatch.setattr(tm,'ATTEMPTS',{})
    monkeypatch.setattr(tm,'CHECKS',{})
    monkeypatch.setattr(tm,'probe',Mock(return_value='healthy'))
    return tmp_path


def test_manual_install_verifies_and_updates_selected_projects(local):
    result=tm.install('both',{'54':TOKEN})
    assert result['status']=='saved'
    for paths in tm.paths('both').values():assert paths['54'].read_text()==TOKEN
    serialized=json.dumps(result)
    assert TOKEN not in serialized
    assert len([row for row in result['tokens'] if row['status']=='healthy'])==2


def test_rejected_or_unreachable_candidate_preserves_active_token(local):
    path=tm.paths('reward')['reward']['54'];path.parent.mkdir(parents=True);path.write_text('old-token')
    for verdict in ('expired','unknown'):
        tm.probe.return_value=verdict
        with pytest.raises(tm.TokenError):tm.install('reward',{'54':TOKEN})
        assert path.read_text()=='old-token'


def test_failed_multi_file_write_restores_old_tokens(local,monkeypatch):
    for paths in tm.paths('both').values():
        paths['54'].parent.mkdir(parents=True);paths['54'].write_text('old-token')
    original=tm.atomic;count=0
    def atomic(path,data):
        nonlocal count
        count+=1
        if count==2:raise OSError('disk error')
        return original(path,data)
    monkeypatch.setattr(tm,'atomic',atomic)
    with pytest.raises(tm.TokenError):tm.install('both',{'54':TOKEN})
    assert all(paths['54'].read_text()=='old-token' for paths in tm.paths('both').values())


def test_login_without_sms_saves_verified_token(local,monkeypatch):
    request=Mock(return_value={'status':True,'token':TOKEN});monkeypatch.setattr(tm,'request_json',request)
    result=tm.begin('owner',{'kind':'54','scope':'reward','username':'user','password':'secret'})
    assert result['status']=='saved'
    assert tm.CHALLENGES=={}


def test_sms_binding_and_login_extra(local,monkeypatch):
    request=Mock(side_effect=[{'status':True},{'status':True,'token':TOKEN}]);monkeypatch.setattr(tm,'request_json',request)
    first=tm.begin('owner',{'kind':'54','scope':'reward','username':'user','password':'private-password'})
    assert first['status']=='otp' and 'private-password' not in json.dumps(first)
    with pytest.raises(tm.TokenError):tm.complete('other-owner',{'challenge':first['challenge'],'code':'12345'})
    result=tm.complete('owner',{'challenge':first['challenge'],'code':'12345'})
    assert result['status']=='saved'
    assert request.call_args.args[2]['type']=='sms'
    assert tm.CHALLENGES=={}


def test_expired_challenge_does_not_call_login(local,monkeypatch):
    request=Mock(return_value={'status':True});monkeypatch.setattr(tm,'request_json',request)
    first=tm.begin('owner',{'kind':'HK','scope':'reward','username':'user','password':'private-password'})
    tm.CHALLENGES[first['challenge']]['expires']=0
    with pytest.raises(tm.TokenError):tm.complete('owner',{'challenge':first['challenge'],'code':'12345'})
    assert request.call_count==1


def test_smart_captcha_uses_separate_company_credentials(local,monkeypatch):
    image=base64.b64encode(b'\x89PNG\r\n\x1a\n').decode()
    request=Mock(side_effect=[{'data':{'token':'private-captcha-token','image':image}},
        {'hamkadeh':{'access':'hk-test-token-123456789'},'mahsul':{'token':'54-test-token-123456789'}}])
    monkeypatch.setattr(tm,'request_json',request)
    first=tm.begin('owner',{'kind':'smart','scope':'both'})
    assert first['status']=='captcha'
    assert 'private-captcha-token' not in json.dumps(first)
    tm.complete('owner',{'challenge':first['challenge'],'username':'gozareshat','password':'private-password','code':'abcd'})
    for paths in tm.paths('both').values():
        assert paths['SP-HK'].read_text()=='hk-test-token-123456789'
        assert paths['SP-54'].read_text()=='54-test-token-123456789'


def test_local_expiry_and_changed_file_invalidate_healthy_cache(local):
    tm.install('reward',{'54':TOKEN})
    path=tm.paths('reward')['reward']['54'];path.write_text('different-test-token')
    row=next(r for r in tm.status() if r['scope']=='reward' and r['key']=='54')
    assert row['status']=='unverified'
    payload=base64.urlsafe_b64encode(json.dumps({'exp':time.time()-10}).encode()).decode().rstrip('=')
    path.write_text('header.'+payload+'.signature')
    row=next(r for r in tm.status() if r['scope']=='reward' and r['key']=='54')
    assert row['status']=='expired'


@pytest.mark.parametrize('value',['','short','a token with spaces',None])
def test_invalid_pasted_token_never_checks_network(local,value):
    with pytest.raises(tm.TokenError):tm.install('reward',{'54':value})
    tm.probe.assert_not_called()


def test_throttled_login(local):
    for _ in range(12):tm.throttle('owner')
    with pytest.raises(tm.TokenError):tm.throttle('owner')


@pytest.mark.parametrize('code,content,body,expected',[(401,'application/json',b'{}','expired'),
    (200,'text/html',b'<html>login</html>','unknown'),(503,'application/json',b'{}','unknown'),
    (200,'application/json',b'{"status":false}','expired'),(200,'application/json',b'[{"id":1}]','healthy')])
def test_probe_rejects_http_and_application_auth_failures(monkeypatch,code,content,body,expected):
    response=Mock();response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
    response.status_code=code;response.headers={'Content-Type':content};response.iter_content.return_value=iter([body])
    monkeypatch.setattr(tm.requests,'request',Mock(return_value=response))
    assert tm.probe('SP-54',TOKEN)==expected


def test_token_routes_auth_csrf_and_safe_metadata(local,monkeypatch,tmp_path):
    from ui import create_app,security
    from werkzeug.security import generate_password_hash
    monkeypatch.setattr(security,'generate_password_hash',lambda password:generate_password_hash(password,method='pbkdf2:sha256:1000'))
    monkeypatch.setattr(security,'AUTH_FILE',tmp_path/'auth.json')
    app=create_app({},threading.Lock());app.config['TESTING']=True;client=app.test_client()
    assert client.get('/tokens').status_code==302
    assert client.get('/api/tokens').status_code==401
    client.get('/login')
    with client.session_transaction() as session:csrf=session['csrf']
    client.post('/login',data={'csrf':csrf,'username':'admin','password':'a long test password'})
    assert client.get('/tokens').status_code==200
    assert '/tokens?scope=database' in client.get('/database/panel/app.js').text
    with client.session_transaction() as session:csrf=session['csrf']
    assert client.post('/api/tokens',json={'operation':'manual','key':'54','scope':'reward','token':TOKEN}).status_code==403
    result=client.post('/api/tokens',json={'operation':'manual','key':'54','scope':'reward','token':TOKEN},headers={'X-Admin-CSRF':csrf})
    assert result.status_code==200 and TOKEN not in result.text
    assert TOKEN not in client.get('/api/tokens').text
    assert client.post('/api/tokens',json=[],headers={'X-Admin-CSRF':csrf}).status_code==400
