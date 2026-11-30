"""Read/edit the existing Windows task without calling Start-ScheduledTask."""
import json
from pathlib import Path
import subprocess
import threading

SCRIPT = Path(__file__).resolve().parents[2]/'tools'/'adcost_schedule.ps1'
LOCK = threading.Lock()


def validate(body):
    if not isinstance(body, dict):
        raise ValueError('تنظیمات نامعتبر است.')
    for key, low, high in [('interval',1,12),('start',0,23),('end',1,24)]:
        value = body.get(key)
        if type(value) is not int or not low <= value <= high:
            raise ValueError('فاصله باید ۱ تا ۱۲ ساعت و بازهٔ روزانه بین ۰ تا ۲۴ باشد.')
    if body['end'] <= body['start']:
        raise ValueError('ساعت پایان باید بعد از شروع باشد؛ برای شبانه‌روزی ۰ تا ۲۴ انتخاب کنید.')
    if body['interval'] > body['end']-body['start']:
        raise ValueError('فاصلهٔ بررسی نباید از طول بازهٔ روزانه بیشتر باشد.')
    if type(body.get('enabled')) is not bool:
        raise ValueError('وضعیت فعال بودن زمان‌بندی نامعتبر است.')
    return {key:body[key] for key in ('interval','start','end','enabled')}


def run(mode='Read', body=None):
    from ui.services.adcost_state import ROOT
    args=['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(SCRIPT),'-Mode',mode,'-ExpectedRoot',str(ROOT)]
    if mode == 'Save':
        value=validate(body)
        args += ['-IntervalHours',str(value['interval']),'-StartHour',str(value['start']),'-EndHour',str(value['end']),'-EnabledValue',str(int(value['enabled']))]
    with LOCK:
        completed=subprocess.run(args,capture_output=True,encoding='utf-8',errors='replace',timeout=20,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if completed.returncode:
        raise RuntimeError('خواندن یا ذخیرهٔ Task Scheduler ناموفق بود؛ وجود تسک AdCost_Telegram و دسترسی حساب ویندوز را بررسی کنید.')
    return json.loads(completed.stdout)
