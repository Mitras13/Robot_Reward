from collections import Counter
from datetime import datetime, timedelta, timezone
import jdatetime

TEHRAN=timezone(timedelta(hours=3,minutes=30))


def day_value(value=None):
    try:
        return jdatetime.datetime.strptime(value,'%Y/%m/%d').date() if value else jdatetime.datetime.fromgregorian(datetime=datetime.now(TEHRAN)).date()
    except (TypeError,ValueError):
        raise ValueError('روز بررسی مغایرت را به صورت تاریخ شمسی معتبر وارد کنید.') from None


def categories(errors):
    result=set()
    for error in (errors or '').split(' | '):
        if not error.strip(): continue
        if 'تاریخ' in error: result.add('تاریخ گزارش')
        elif error.startswith('جمع ') and ('عاملیت' in error or 'بستر' in error): result.add('جمع عاملیت‌ها')
        elif error.startswith('جمع ') and ('محصول' in error or 'موضوع' in error): result.add('جمع محصول / موضوع')
        elif 'مبلغ' in error or 'مجموع' in error: result.add('مبلغ و مجموع')
        elif 'محصول' in error or 'موضوع' in error: result.add('تفکیک محصول / موضوع')
        elif 'عاملیت' in error or 'بستر' in error: result.add('تفکیک عاملیت / بستر')
        elif 'شرکت' in error or 'سرپرست' in error: result.add('اطلاعات شرکت / سرپرست')
        else: result.add('سایر مغایرت‌ها')
    return result or {'علت ثبت‌نشده'}


def summarize_reasons(rows):
    counts=Counter()
    for row in rows:
        for reason in categories(row['Errors']): counts[reason]+=row['count']
    return [{'reason':key,'count':value} for key,value in counts.most_common()]


def snapshot(cur, filters, query):
    from adcost_bot import config
    day=day_value(filters.get('quality_day'))
    day_text=day.strftime('%Y/%m/%d')
    start=datetime.combine(day.togregorian(),datetime.min.time())
    end=start+timedelta(days=1)
    where,params=['DeletedAt IS NULL'],[]
    company={'5040':'54','همکده':'HK'}.get(filters.get('company'))
    if company: where.append('Company=?');params.append(company)
    if filters.get('supervisor'): where.append('Supervisor=?');params.append(filters['supervisor'])
    scope=' AND '.join(where);table=f'dbo.[{config.MSG_TABLE}]'
    summary=query(cur,f'''SELECT COUNT_BIG(*) AS total_open,
      COALESCE(SUM(CASE WHEN ReportDate=? THEN CAST(1 AS BIGINT) ELSE 0 END),0) AS day_open,
      MIN(SentAt) AS oldest,
      COALESCE(SUM(CASE WHEN MessageId>0 AND SentAt>=? AND (Source='bot' OR RepliedAt IS NOT NULL)
      AND (RepliedErrors IS NULL OR RepliedErrors<>Errors) THEN CAST(1 AS BIGINT) ELSE 0 END),0) AS awaiting_reply
      FROM {table} WHERE {scope} AND Status='needs_review' ''',[day_text,datetime.now(TEHRAN).replace(tzinfo=None)-timedelta(days=7),*params])[0]
    reasons=summarize_reasons(query(cur,f"SELECT Errors,COUNT_BIG(*) AS count FROM {table} WHERE {scope} AND Status='needs_review' GROUP BY Errors",params))
    by_day=query(cur,f"SELECT TOP (14) ReportDate AS day,COUNT_BIG(*) AS count FROM {table} WHERE {scope} AND Status='needs_review' GROUP BY ReportDate ORDER BY ReportDate DESC",params)
    supervisors=query(cur,f"SELECT TOP (10) Supervisor,Company,COUNT_BIG(*) AS count FROM {table} WHERE {scope} AND Status='needs_review' GROUP BY Supervisor,Company ORDER BY count DESC,Supervisor",params)
    open_messages=query(cur,f"SELECT TOP (50) MessageId,ReportDate,Company,Supervisor,Errors,SentAt FROM {table} WHERE {scope} AND Status='needs_review' ORDER BY CASE WHEN ReportDate=? THEN 0 ELSE 1 END,SentAt ASC,MessageId",[*params,day_text])
    result={'day':day_text,**summary,'reasons':reasons,'by_day':by_day,'supervisors':supervisors,'open_messages':open_messages}
    exists=query(cur,"SELECT OBJECT_ID('dbo.AdCost_DiscrepancyHistory','U') AS id")[0]['id']
    result['history_available']=bool(exists)
    if exists:
        history_where,history_params=['1=1'],[]
        if company: history_where.append('Company=?');history_params.append(company)
        if filters.get('supervisor'):history_where.append('Supervisor=?');history_params.append(filters['supervisor'])
        clause=' AND '.join(history_where)
        result['history']=query(cur,f'''SELECT
          COUNT_BIG(*) AS episodes,
          COALESCE(SUM(CASE WHEN IsBaseline=1 THEN CAST(1 AS BIGINT) ELSE 0 END),0) AS baseline,
          COALESCE(SUM(CASE WHEN IsBaseline=0 AND FirstSeenAt>=? AND FirstSeenAt<? THEN CAST(1 AS BIGINT) ELSE 0 END),0) AS detected_day,
          COALESCE(SUM(CASE WHEN ResolutionStatus='loaded' AND ResolvedAt>=? AND ResolvedAt<? THEN CAST(1 AS BIGINT) ELSE 0 END),0) AS resolved_day,
          MIN(FirstSeenAt) AS tracking_since
          FROM dbo.AdCost_DiscrepancyHistory WHERE {clause}''',[start,end,start,end,*history_params])[0]
    return result
