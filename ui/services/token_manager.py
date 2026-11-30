"""Operator-driven token renewal. Credentials/challenges never enter cookies or logs."""
import base64
from datetime import datetime, timezone
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import secrets
import tempfile
import threading
import time

import jdatetime
import requests

from API_Downloader.refresh_token import CONFIG
from API_Downloader.login_smart_panel import CONFIG as SMART_CONFIG

ROOT=Path(__file__).resolve().parents[2]
DATABASE_ROOT=Path(os.environ.get('DOWNLOADER_ROOT','E:/Robot_Downloader_sql'))
LOCK=threading.RLock()
CHALLENGES={}
ATTEMPTS={}
CHECKS={}
LABELS={'54':'اصلی ۵۰۴۰','HK':'اصلی همکده','SP-54':'هوشمند ۵۰۴۰','SP-HK':'هوشمند همکده'}


class TokenError(ValueError):
    pass


def paths(scope):
    if scope not in ('reward','database','both'):
        raise TokenError('محل اعمال توکن معتبر انتخاب کنید.')
    result={}
    if scope in ('reward','both'):
        folder=ROOT/'API_Downloader'
        result['reward']={key:folder/name for key,name in {'54':'token54.txt','HK':'tokenHK.txt','SP-54':'tokenSmartPanel54.txt','SP-HK':'tokenSmartPanel.txt'}.items()}
    if scope in ('database','both'):
        folder=DATABASE_ROOT/'tokens'
        result['database']={key:folder/name for key,name in {'54':'token54.txt','HK':'tokenHK.txt','SP-54':'tokenSmartPanel54.txt','SP-HK':'tokenSmartPanelHK.txt'}.items()}
    return result


def expiry(token):
    try:
        part=token.split('.')[1]
        value=json.loads(base64.urlsafe_b64decode(part+'='*(-len(part)%4))).get('exp')
        return float(value) if isinstance(value,(float,int)) and math.isfinite(value) and 0<=value<=253402214400 else None
    except (ValueError,IndexError,TypeError):
        return None


def clean_token(token):
    if not isinstance(token,str): raise TokenError('توکن معتبر وارد کنید.')
    token=token.strip().removeprefix('Bearer ').strip()
    if not 16<=len(token)<=16000 or any(c.isspace() for c in token):
        raise TokenError('ساختار توکن معتبر نیست.')
    end=expiry(token)
    if end is not None and end<=time.time(): raise TokenError('توکن واردشده منقضی شده است.')
    return token


def probe(key,token):
    if not isinstance(key,str) or key not in LABELS: raise TokenError('نوع توکن نامعتبر است.')
    smart=key.startswith('SP-')
    if smart:
        host='5040-product.5040.me' if key=='SP-54' else '5040.5040.me'
        url=f'https://{host}/api/user/LeaderAds/'
        method,params,payload='GET',None,None
    else:
        name='54.FCR' if key=='54' else 'HK.SCL'
        module=importlib.import_module('API_Downloader.'+name)
        moment=jdatetime.datetime.now()
        method,url,params=module.METHOD,module.URL,module.build_params(moment,moment)
        payload={} if key=='54' else None
    bearer=smart or key=='54'
    headers={'Accept':'application/json','X-Requested-With':'XMLHttpRequest'}
    if bearer: headers['Authorization']='Bearer '+token
    try:
        with requests.request(method,url,params=params,json=payload,headers=headers,
                cookies=None if bearer else {'token':token},timeout=(8,18),allow_redirects=False,stream=True) as response:
            if response.status_code in (401,403):return 'expired'
            if response.status_code!=200 or 'text/html' in response.headers.get('Content-Type','').lower():return 'unknown'
            sample=next(response.iter_content(chunk_size=4096),b'').lstrip()
            if not sample or sample.lower().startswith((b'<html',b'<!doctype')):return 'unknown'
            if sample.startswith(b'{'):
                try:
                    content=json.loads(sample)
                    if content.get('status') is False or content.get('success') is False:return 'expired'
                except (ValueError,AttributeError):pass
            return 'healthy'
    except requests.RequestException:
        return 'unknown'


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def status():
    rows=[]
    with LOCK:
        for scope,items in paths('both').items():
            for key,path in items.items():
                state='missing';end=None;checked=None
                try:
                    token=path.read_text(encoding='utf-8').strip()
                    if token:
                        end=expiry(token)
                        state='expired' if end is not None and end<=time.time() else 'unverified'
                        cache=CHECKS.get((scope,key))
                        if state!='expired' and cache and cache['digest']==digest(token) and time.time()-cache['at']<900:
                            state=cache['status'];checked=cache['at']
                except OSError: pass
                rows.append({'scope':scope,'key':key,'label':LABELS[key],'status':state,
                    'expires':datetime.fromtimestamp(end,timezone.utc).isoformat() if end is not None else None,
                    'checked':checked})
    return rows


def check(scope,key):
    selected=paths(scope)
    if not isinstance(key,str) or key not in LABELS:raise TokenError('نوع توکن معتبر نیست.')
    for area,items in selected.items():
        try:token=items[key].read_text(encoding='utf-8').strip()
        except OSError:continue
        state=probe(key,token) if token else 'missing'
        with LOCK:CHECKS[(area,key)]={'digest':digest(token),'status':state,'at':time.time()}
    return {'tokens':status()}


def atomic(path,data):
    # Temporary filenames match each repository's token*.txt ignore rules.
    path.parent.mkdir(parents=True,exist_ok=True)
    handle=tempfile.NamedTemporaryFile(prefix='token',suffix='.txt',dir=path.parent,delete=False)
    try:
        with handle:
            handle.write(data);handle.flush();os.fsync(handle.fileno())
        os.replace(handle.name,path)
    finally:
        Path(handle.name).unlink(missing_ok=True)


def install(scope,candidates):
    selected=paths(scope)
    candidates={key:clean_token(value) for key,value in candidates.items()}
    for key,value in candidates.items():
        verdict=probe(key,value)
        if verdict!='healthy':
            raise TokenError('توکن جدید تأیید نشد؛ توکن قبلی حفظ شد. '+('ورود رد شده یا توکن منقضی است.' if verdict=='expired' else 'ارتباط یا پاسخ API نامشخص است؛ دوباره بررسی کنید.'))
    with LOCK:
        changed=[]
        try:
            for area,items in selected.items():
                for key,value in candidates.items():
                    path=items[key]
                    old=path.read_bytes() if path.exists() else None
                    atomic(path,value.encode('utf-8'))
                    changed.append((path,old))
        except OSError:
            for path,old in reversed(changed):
                if old is None:path.unlink(missing_ok=True)
                else:atomic(path,old)
            raise TokenError('ذخیرهٔ توکن ناموفق بود؛ دسترسی فایل‌ها را بررسی کنید.') from None
        for area in selected:
            for key,value in candidates.items():
                CHECKS[(area,key)]={'digest':digest(value),'status':'healthy','at':time.time()}
    return {'status':'saved','message':'توکن جدید تأیید و فعال شد.','tokens':status(),'updated':list(candidates),'scope':scope}


def request_json(method,url,payload=None):
    try:
        with requests.request(method,url,json=payload,headers={'Accept':'application/json'},timeout=(8,20),allow_redirects=False) as response:
            if response.status_code!=200:raise TokenError(f'ورود توسط سرویس رد شد (HTTP {response.status_code}).')
            data=response.json()
            if not isinstance(data,dict) or data.get('status') is False:raise TokenError('نام کاربری، رمز یا کد تأیید پذیرفته نشد.')
            return data
    except (requests.RequestException,ValueError) as exc:
        if isinstance(exc,TokenError):raise
        raise TokenError('ارتباط با سرویس ورود ناموفق بود؛ دوباره تلاش کنید.') from None


def throttle(owner):
    with LOCK:
        current=time.time()
        for key in list(CHALLENGES):
            if CHALLENGES[key]['expires']<current:CHALLENGES.pop(key,None)
        for key in list(ATTEMPTS):
            ATTEMPTS[key]=[stamp for stamp in ATTEMPTS[key] if current-stamp<900]
            if not ATTEMPTS[key]:ATTEMPTS.pop(key,None)
        recent=ATTEMPTS.setdefault(owner,[])
        if len(recent)>=12:raise TokenError('تعداد تلاش‌ها زیاد است؛ ۱۵ دقیقه بعد دوباره امتحان کنید.')
        recent.append(current)


def challenge(owner,values):
    identifier=secrets.token_urlsafe(24)
    with LOCK:
        # A fresh request replaces old challenge material for this session.
        for key in list(CHALLENGES):
            if CHALLENGES[key]['owner']==owner:CHALLENGES.pop(key,None)
        if len(CHALLENGES)>=64:raise TokenError('تعداد درخواست‌های ورود فعال زیاد است؛ کمی بعد تلاش کنید.')
        CHALLENGES[identifier]={**values,'owner':owner,'expires':time.time()+300,'attempts':0}
    def forget():
        with LOCK:CHALLENGES.pop(identifier,None)
    timer=threading.Timer(300,forget);timer.daemon=True;timer.start()
    return identifier


def begin(owner,body):
    throttle(owner)
    scope=body.get('scope');paths(scope)
    kind=body.get('kind')
    if kind=='smart':
        cfg=SMART_CONFIG['54'];data=request_json('GET',cfg['captcha_url']).get('data',{})
        if not isinstance(data,dict):raise TokenError('پاسخ سرویس کپچا معتبر نیست.')
        image=data.get('image');captcha=data.get('token')
        if not isinstance(image,str) or not isinstance(captcha,str) or len(image)>1000000:
            raise TokenError('تصویر کپچا از سرویس دریافت نشد.')
        try:
            image=image.split(',',1)[-1] if image.startswith('data:') else image
            raw=base64.b64decode(image,validate=True)
        except ValueError:raise TokenError('تصویر کپچا معتبر نیست.') from None
        if not raw.startswith((b'\xff\xd8',b'\x89PNG',b'GIF8')):raise TokenError('فرمت تصویر کپچا معتبر نیست.')
        mime='image/png' if raw.startswith(b'\x89PNG') else 'image/gif' if raw.startswith(b'GIF8') else 'image/jpeg'
        identifier=challenge(owner,{'kind':'smart','scope':scope,'captcha':captcha})
        return {'status':'captcha','challenge':identifier,'image':'data:'+mime+';base64,'+image}
    if not isinstance(kind,str) or kind not in CONFIG:raise TokenError('شرکت معتبر انتخاب کنید.')
    username,password=body.get('username'),body.get('password')
    if not isinstance(username,str) or not username.strip() or not isinstance(password,str) or not password or len(username)>150 or len(password)>500:
        raise TokenError('نام کاربری و رمز سرویس را وارد کنید.')
    cfg=CONFIG[kind]
    data=request_json(cfg['send_method'].upper(),cfg['send_code_url'],{'type':'sms','username':username.strip(),'password':password})
    if data.get('token'):return install(scope,{kind:data['token']})
    identifier=challenge(owner,{'kind':kind,'scope':scope,'username':username.strip(),'password':password})
    return {'status':'otp','challenge':identifier,'message':'کد پیامکی سرویس را وارد کنید.'}


def complete(owner,body):
    throttle(owner)
    identifier=body.get('challenge','')
    if not isinstance(identifier,str) or len(identifier)>100:raise TokenError('شناسهٔ درخواست ورود معتبر نیست.')
    with LOCK:
        item=CHALLENGES.get(identifier)
        if not item or item['owner']!=owner or item['expires']<time.time():raise TokenError('درخواست ورود منقضی شده؛ دوباره شروع کنید.')
        if item['attempts']>=4:
            CHALLENGES.pop(identifier,None);raise TokenError('تعداد کدهای اشتباه زیاد است؛ ورود را دوباره شروع کنید.')
        item['attempts']+=1;item=dict(item)
    code=str(body.get('code','')).strip()
    if not code or len(code)>30:raise TokenError('کد تأیید را وارد کنید.')
    kind=item['kind']
    if kind=='smart':
        username=body.get('username','gozareshat');password=body.get('password')
        if not isinstance(username,str) or not username.strip() or len(username)>150 or not isinstance(password,str) or not password or len(password)>500:
            raise TokenError('نام کاربری و رمز پنل هوشمند لازم است.')
        data=request_json('POST',SMART_CONFIG['54']['login_url'],{'username':username.strip(),'password':password,'code':code,'token':item['captcha']})
        try:candidates={'SP-HK':data['hamkadeh']['access'],'SP-54':data['mahsul']['token']}
        except (KeyError,TypeError):raise TokenError('پاسخ ورود شامل هر دو توکن پنل هوشمند نبود.') from None
    else:
        cfg=CONFIG[kind]
        data=request_json('POST',cfg['login_url'],{'username':item['username'],'password':item['password'],'code':code,**cfg.get('login_extra',{})})
        if not data.get('token'):raise TokenError('سرویس ورود توکن برنگرداند.')
        candidates={kind:data['token']}
    with LOCK:CHALLENGES.pop(identifier,None)
    return install(item['scope'],candidates)
