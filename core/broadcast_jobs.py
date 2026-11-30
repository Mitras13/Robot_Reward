"""Durable one-off broadcasts. Uses the existing single sender and frozen recipients."""
import csv
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
import threading
import uuid

import jdatetime

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT/'logs'/'broadcast_jobs.sqlite3'
TEHRAN = timezone(timedelta(hours=3, minutes=30))
LOCK = threading.RLock()
_recovered = False


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute('''CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY, request_key TEXT UNIQUE NOT NULL, title TEXT NOT NULL,
        text TEXT NOT NULL, company TEXT NOT NULL, version TEXT NOT NULL,
        due TEXT NOT NULL, status TEXT NOT NULL, recipients TEXT NOT NULL, source TEXT NOT NULL,
        created TEXT NOT NULL, updated TEXT NOT NULL, ok INTEGER DEFAULT 0,
        failed INTEGER DEFAULT 0, error TEXT DEFAULT '')''')
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def now():
    return datetime.now(TEHRAN)


def audience(company):
    if company not in ('54', 'HK'):
        raise ValueError('شرکت معتبر انتخاب کنید.')
    files = list((ROOT/'raw_data'/'SPK'/company).glob('*.csv'))
    if not files:
        raise ValueError('خروجی کارشناسان این شرکت موجود نیست؛ ابتدا گزارش SPK را دریافت کنید.')
    source = max(files, key=lambda p: p.stat().st_mtime)
    recipients, seen = [], set()
    with source.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if not {'AAName', 'supervisor__name'}.issubset(reader.fieldnames or []):
            raise ValueError('ستون‌های فهرست کارشناسان معتبر نیست.')
        for row in reader:
            name = (row.get('AAName') or '').strip()
            supervisor = (row.get('supervisor__name') or '').strip()
            key = name.replace('ي', 'ی').replace('ك', 'ک').replace('\u200c', ' ')
            if not name or name in ('5040', 'همکده', 'جمع', 'مجموع') or not supervisor or supervisor in ('0', 'nan', 'None') or 'تست' in name or key in seen:
                continue
            seen.add(key)
            recipients.append(name)
    if not recipients:
        raise ValueError('کارشناس معتبری در آخرین خروجی پیدا نشد.')
    return {'recipients': recipients, 'count': len(recipients), 'source': source.name,
            'updated': datetime.fromtimestamp(source.stat().st_mtime, TEHRAN).isoformat(timespec='seconds')}


def parse_due(value):
    try:
        # Explicit Jalali input; timezone never depends on the host configuration.
        date, clock = value.strip().split(' ')
        year, month, day = map(int, date.split('/'))
        hour, minute = map(int, clock.split(':'))
        return jdatetime.datetime(year, month, day, hour, minute).togregorian().replace(tzinfo=TEHRAN)
    except (AttributeError, TypeError, ValueError):
        raise ValueError('زمان را به صورت تاریخ شمسی و ساعت وارد کنید؛ نمونه: 1405/08/15 09:30') from None


def public(row):
    item = dict(row)
    item['recipient_count'] = len(json.loads(item.pop('recipients')))
    item.pop('request_key', None)
    item['due_jalali'] = jdatetime.datetime.fromgregorian(datetime=datetime.fromisoformat(item['due']).replace(tzinfo=None)).strftime('%Y/%m/%d %H:%M')
    return item


def list_jobs():
    with LOCK, connect() as conn:
        return [public(row) for row in conn.execute('SELECT * FROM jobs ORDER BY created DESC LIMIT 100')]


def create(body):
    if not isinstance(body, dict):
        raise ValueError('درخواست نامعتبر است.')
    title, text = str(body.get('title', '')).strip(), str(body.get('text', '')).strip()
    company, version = body.get('company'), str(body.get('version', ''))
    action = body.get('action', 'draft')
    key = str(body.get('request_key', ''))
    if not title or len(title)>120 or not text or len(text)>4000:
        raise ValueError('عنوان تا ۱۲۰ و متن بین ۱ تا ۴۰۰۰ کاراکتر لازم است.')
    if version not in ('1', '2', '3') or action not in ('draft', 'schedule', 'now') or not 16<=len(key)<=80:
        raise ValueError('نسخه، نوع ارسال یا شناسهٔ درخواست معتبر نیست.')
    with LOCK, connect() as conn:
        existing = conn.execute('SELECT * FROM jobs WHERE request_key=?', (key,)).fetchone()
        if existing:
            return public(existing)
    due = parse_due(body.get('due', '')) if action == 'schedule' else now()
    if action == 'schedule' and due <= now():
        raise ValueError('زمان ارسال باید در آینده باشد.')
    with LOCK, connect() as conn:
        existing = conn.execute('SELECT * FROM jobs WHERE request_key=?', (key,)).fetchone()
        if existing:
            return public(existing)
        roster = audience(company)
        expected_source = body.get('source')
        if expected_source != roster['source']:
            raise ValueError('فهرست مخاطبان تغییر کرده است؛ دوباره پیش‌نمایش مخاطبان را دریافت کنید.')
        identifier, stamp = uuid.uuid4().hex, now().isoformat()
        status = 'draft' if action == 'draft' else 'scheduled'
        conn.execute('INSERT INTO jobs(id,request_key,title,text,company,version,due,status,recipients,source,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
            (identifier,key,title,text,company,version,due.isoformat(),status,json.dumps(roster['recipients'],ensure_ascii=False),roster['source'],stamp,stamp))
        return public(conn.execute('SELECT * FROM jobs WHERE id=?', (identifier,)).fetchone())


def action(identifier, operation):
    with LOCK, connect() as conn:
        row = conn.execute('SELECT * FROM jobs WHERE id=?', (identifier,)).fetchone()
        if not row:
            raise ValueError('پیام پیدا نشد.')
        if row['status'] not in ('draft', 'scheduled'):
            raise ValueError('پیام وارد صف ارسال شده؛ تغییر یا لغو آن ممکن نیست.')
        if operation == 'cancel':
            conn.execute('UPDATE jobs SET status=?,updated=? WHERE id=?', ('cancelled',now().isoformat(),identifier))
        elif operation == 'send':
            conn.execute('UPDATE jobs SET status=?,due=?,updated=? WHERE id=?', ('scheduled',now().isoformat(),now().isoformat(),identifier))
        else:
            raise ValueError('عملیات نامعتبر است.')


def update(identifier, status, ok=None, failed=None, error=''):
    with LOCK, connect() as conn:
        conn.execute('UPDATE jobs SET status=?,ok=COALESCE(?,ok),failed=COALESCE(?,failed),error=?,updated=? WHERE id=?',
            (status,ok,failed,str(error)[:500],now().isoformat(),identifier))


def recover_dispatches():
    """An outbox file owns recovery after persistence; only pre-persist claims reset."""
    from Senders import sender_thread
    pending_ids = set()
    for path in Path(sender_thread.OUTBOX_PENDING_DIR).glob('*.json'):
        try:
            messages = json.loads(path.read_text(encoding='utf-8'))
            if messages:
                pending_ids.add(messages[0].get('broadcast_id'))
        except (OSError, ValueError, TypeError, AttributeError):
            continue
    with LOCK, connect() as conn:
        rows = conn.execute("SELECT id FROM jobs WHERE status='dispatching'").fetchall()
        for row in rows:
            conn.execute('UPDATE jobs SET status=? WHERE id=?', ('queued' if row['id'] in pending_ids else 'scheduled',row['id']))


def dispatch_due():
    from Senders import sender_thread
    from Senders.message import OutboundMessage
    global _recovered
    if not _recovered:
        recover_dispatches()
        _recovered = True
    with LOCK, connect() as conn:
        rows = conn.execute("SELECT * FROM jobs WHERE status='scheduled' AND due<=? ORDER BY due", (now().isoformat(),)).fetchall()
        claimed = []
        for row in rows:
            if now()-datetime.fromisoformat(row['due']) > timedelta(hours=24):
                conn.execute("UPDATE jobs SET status='expired',error=? WHERE id=?", ('بیش از ۲۴ ساعت از موعد گذشته؛ ارسال انجام نشد.',row['id']))
                continue
            conn.execute("UPDATE jobs SET status='dispatching' WHERE id=?", (row['id'],))
            claimed.append(dict(row))
    for job in claimed:
        try:
            messages = [OutboundMessage(reward_id='broadcast-'+job['id'],slot='00:00',panel_user_id='',chat_user_id='',
                contact=name,text=job['text'],sender_version=job['version'],broadcast_id=job['id']) for name in json.loads(job['recipients'])]
            sender_thread.submit(messages, require_persistence=True,
                before_enqueue=lambda identifier=job['id']: update(identifier,'queued'))
        except Exception as exc:
            update(job['id'],'failed',error=f'ثبت در صف ناموفق بود: {type(exc).__name__}')
