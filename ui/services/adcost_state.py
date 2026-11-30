"""Bounded, parameterized, read-only SQL queries; never starts the bot."""
import os
from pathlib import Path
import sys
import json
import subprocess
import time
from datetime import datetime

ROOT = Path(os.environ.get('ADCOST_ROOT', 'E:/AdCost-Bot'))
sys.path.append(str(ROOT))
_TASK_CACHE = (0, {})


def task_status():
    global _TASK_CACHE
    if time.monotonic() - _TASK_CACHE[0] < 30:
        return _TASK_CACHE[1]
    try:
        from ui.services import adcost_schedule
        value = adcost_schedule.run()
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired):
        value = {'state': 'unknown', 'error':'زمان‌بندی ویندوز خوانده نشد.'}
    _TASK_CACHE = (time.monotonic(), value)
    return value


def query(cur, sql, params=()):
    cur.execute(sql, *params)
    columns = [c[0] for c in cur.description]
    return [dict(zip(columns, (str(v) if hasattr(v, 'isoformat') else v for v in row))) for row in cur.fetchall()]


def snapshot(filters):
    from adcost_bot import db, config
    result = {'connected': False, 'database': config.SQL_DATABASE}
    conn = None
    try:
        conn = db.connect()
        conn.timeout = 12
        cur = conn.cursor()
        where, params = ['1=1'], []
        for field, op, key in [('شرکت', '=', 'company'), ('تاریخ', '>=', 'from'), ('تاریخ', '<=', 'to'), ('سرپرست', '=', 'supervisor')]:
            if filters.get(key):
                where.append(f'[{field}] {op} ?')
                params.append(filters[key])
        if filters.get('tests') == 'exclude':
            where.append('[تست] = 0')
        clause = ' AND '.join(where)
        view = f'dbo.[{config.VIEW_BY_AGENCY}]'
        result['totals'] = query(cur, f'SELECT [شرکت], SUM([مبلغ]) AS [مبلغ], SUM(CASE WHEN [تست]=1 THEN [مبلغ] ELSE 0 END) AS [هزینه تست], COUNT_BIG(*) AS [ردیف] FROM {view} WHERE {clause} GROUP BY [شرکت]', params)
        result['daily'] = query(cur, f'SELECT TOP (60) [تاریخ], [شرکت], SUM([مبلغ]) AS [مبلغ] FROM {view} WHERE {clause} GROUP BY [تاریخ],[شرکت] ORDER BY [تاریخ] DESC,[شرکت]', params)
        result['supervisors'] = query(cur, f'SELECT [شرکت],[سرپرست],SUM([مبلغ]) AS [مبلغ] FROM {view} WHERE {clause} GROUP BY [شرکت],[سرپرست] ORDER BY [مبلغ] DESC', params)
        result['details'] = query(cur, f'SELECT TOP (200) [تاریخ],[شرکت],[سرپرست],[بستر],[عاملیت],[مبلغ],[منبع],[تست] FROM {view} WHERE {clause} ORDER BY [تاریخ] DESC,[شرکت],[سرپرست],[بستر],[عاملیت]', params)
        detail = f'dbo.[{config.VIEW_BY_DETAIL}]'
        result['products'] = query(cur, f'SELECT TOP (100) [شرکت],[محصول یا موضوع], SUM([مبلغ]) AS [مبلغ] FROM {detail} WHERE {clause} GROUP BY [شرکت],[محصول یا موضوع] ORDER BY [مبلغ] DESC', params)
        msg_where, msg_params = ['1=1'], []
        for field, op, key in [('Company', '=', 'company'), ('ReportDate', '>=', 'from'), ('ReportDate', '<=', 'to'), ('Supervisor', '=', 'supervisor'), ('Status', '=', 'status')]:
            if filters.get(key):
                msg_where.append(f'[{field}] {op} ?')
                val = filters[key]
                msg_params.append({'5040': '54', 'همکده': 'HK'}.get(val, val) if key == 'company' else val)
        mc = ' AND '.join(msg_where)
        result['statuses'] = query(cur, f'SELECT Status,COUNT_BIG(*) AS [تعداد] FROM dbo.[{config.MSG_TABLE}] WHERE {mc} GROUP BY Status', msg_params)
        result['messages'] = query(cur, f'SELECT TOP (100) MessageId,SentAt,ReportDate,Company,Supervisor,Total,Status,Errors,[Text],ProcessedAt,RepliedAt FROM dbo.[{config.MSG_TABLE}] WHERE {mc} ORDER BY SentAt DESC, MessageId DESC', msg_params)
        result['offset'] = query(cur, f'SELECT TOP (1) LastUpdateId FROM dbo.[{config.STATE_TABLE}]')
        from ui.services import adcost_quality
        result['quality'] = adcost_quality.snapshot(cur, filters, query)
        result['connected'] = True
    except Exception:
        import logging
        logging.getLogger(__name__).exception('AdCost dashboard query failed')
        result['error'] = 'اتصال یا خواندن دیتابیس هزینه ناموفق بود؛ جزئیات در لاگ ثبت شد.'
    finally:
        if conn is not None:
            conn.close()
    result['task'] = task_status()
    result['checked_at'] = datetime.now().isoformat(timespec='seconds')
    result['files'] = [{'name': p.name, 'modified': p.stat().st_mtime, 'bytes': p.stat().st_size} for p in sorted((ROOT/'Excel').glob('*.xlsx'))]
    return result
