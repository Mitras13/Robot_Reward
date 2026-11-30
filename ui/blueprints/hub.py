import re
import subprocess
from flask import Blueprint, Response, abort, jsonify, render_template, request, session, send_file
from ui.services import adcost_state, database_bridge

bp = Blueprint('hub', __name__)


@bp.route('/api/adcost/schedule', methods=['GET','POST'])
def adcost_schedule_api():
    from ui.services import adcost_schedule
    try:
        if request.method=='GET':
            return jsonify(adcost_schedule.run())
        result=adcost_schedule.run('Save', request.get_json(silent=True))
        adcost_state._TASK_CACHE=(0,{})
        return jsonify(result)
    except ValueError as exc:
        return jsonify(error=str(exc)),400
    except (OSError,RuntimeError,subprocess.TimeoutExpired):
        return jsonify(error='ذخیره یا خواندن زمان‌بندی ناموفق بود؛ دسترسی Task Scheduler و وجود تسک AdCost_Telegram را بررسی کنید.'),503


@bp.get('/adcost/files/<name>')
def adcost_file(name):
    root = (adcost_state.ROOT/'Excel').resolve()
    path = (root/name).resolve()
    if path.parent != root or path.suffix.lower() != '.xlsx' or not path.is_file():
        abort(404)
    return send_file(path, as_attachment=True)


@bp.get('/hub')
def hub():
    return render_template('hub.html', active='/hub')


@bp.get('/database')
def database():
    return render_template('database.html', active='/database')


@bp.get('/database/panel/')
@bp.get('/database/panel/<asset>')
def database_asset(asset='index.html'):
    if asset not in ('index.html', 'app.js', 'style.css'):
        abort(404)
    path = database_bridge.ROOT/'panel'/asset
    if not path.is_file():
        return 'پروژهٔ دیتابیس یافت نشد؛ DOWNLOADER_ROOT را بررسی کنید.', 503
    content = path.read_text(encoding='utf-8')
    if asset == 'index.html':
        content = content.replace('</head>', '<script src="/static/js/database-theme.js"></script></head>')
        content = content.replace('href="/style.css"', 'href="/database/panel/style.css"').replace('src="/app.js"', 'src="/database/panel/app.js"').replace('href="/"', 'href="/hub" target="_top"')
    if asset == 'app.js':
        content=content.replace('<div class="token-grid">','<p style="margin-bottom:18px"><a href="/tokens" target="_top">تمدید و فعال‌سازی توکن‌ها ←</a></p><div class="token-grid">')
        content=content.replace('تمدید از ابزار ورود پروژه و ثبت رمز یک‌بارمصرف انجام می‌شود.', '''<a href="/tokens?scope=database&kind=${t.name.startsWith('SmartPanel')?'smart':t.name}" target="_top">تمدید و فعال‌سازی ←</a>''')
        content = content.replace("fetch(path,options)", "fetch('/database/panel'+path,{...options,headers:{...options.headers,'X-Admin-CSRF':csrf}})")
    if asset == 'style.css':
        from pathlib import Path
        content += '\n' + (Path(__file__).resolve().parents[1]/'static/css/database-theme.css').read_text(encoding='utf-8')
    return Response(content, mimetype={'index.html': 'text/html', 'app.js': 'text/javascript', 'style.css': 'text/css'}[asset])


@bp.route('/database/panel/api/<path:action>', methods=['GET', 'POST'])
def database_api(action):
    if request.method == 'GET' and action == 'session':
        return jsonify(csrf=session['csrf'])
    if (request.method, action) not in (('GET', 'state'), ('POST', 'settings'), ('POST', 'tokens/check'), ('POST', 'run')):
        abort(404)
    try:
        return jsonify(database_bridge.call(action, request.get_json(silent=True)))
    except (RuntimeError, OSError):
        return jsonify(error='ارتباط با پنل دیتابیس ناموفق بود؛ مسیر پروژه و لاگ‌ها را بررسی کنید.'), 503


@bp.get('/adcost')
def adcost():
    filters = {key: request.args.get(key, '').strip()[:100] for key in ('company', 'from', 'to', 'supervisor', 'status', 'tests', 'quality_day')}
    error = None
    for key in ('from', 'to'):
        if filters[key] and not re.fullmatch(r'\d{4}/\d{2}/\d{2}', filters[key]):
            error = 'تاریخ را به صورت 1405/08/01 وارد کنید.'
    if filters['from'] and filters['to'] and filters['from'] > filters['to']:
        error = 'تاریخ شروع باید پیش از پایان باشد.'
    from ui.services.adcost_quality import day_value
    try:
        filters['quality_day']=day_value(filters['quality_day']).strftime('%Y/%m/%d')
    except ValueError as exc:
        error=str(exc)
    data = adcost_state.snapshot(filters) if not error else {}
    return render_template('adcost.html', active='/adcost', data=data, filters=filters, error=error)
