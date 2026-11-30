"""Single administrator authentication and same-origin protection for every route."""
import json
import secrets
import threading
import time
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

from flask import abort, jsonify, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from ui.blueprints.reward_drafts import PREVIEW_UPLOAD_LIMIT

AUTH_FILE = Path(__file__).resolve().parents[1] / 'config' / 'admin_auth.json'


def install_security(app):
    guard = threading.Lock()
    attempts = {}
    if AUTH_FILE.exists():
        credentials = json.loads(AUTH_FILE.read_text(encoding='utf-8'))
    else:
        credentials = {'secret': secrets.token_hex(32), 'version': 0}
    app.secret_key = credentials['secret']
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict',
                      PERMANENT_SESSION_LIFETIME=timedelta(hours=8), MAX_CONTENT_LENGTH=2*1024*1024)

    def save():
        AUTH_FILE.parent.mkdir(parents=True, exist_ok=True)
        temp = AUTH_FILE.with_suffix('.tmp')
        temp.write_text(json.dumps(credentials), encoding='utf-8')
        temp.replace(AUTH_FILE)

    def token():
        if 'csrf' not in session:
            session['csrf'] = secrets.token_urlsafe(32)
        return session['csrf']

    app.jinja_env.globals['csrf_token'] = token

    @app.before_request
    def protect():
        if request.host.split(':')[0] not in ('localhost', '127.0.0.1', '192.168.123.111'):
            abort(403)
        if request.method not in ('GET', 'HEAD', 'OPTIONS'):
            if request.endpoint == 'reward_drafts.preview':
                if not session.get('admin') or session.get('version') != credentials.get('version'):
                    abort(403)
                request.max_content_length = PREVIEW_UPLOAD_LIMIT
            origin = request.headers.get('Origin')
            if origin and urlsplit(origin).netloc != request.host:
                abort(403)
            supplied = request.headers.get('X-Admin-CSRF') or request.form.get('csrf')
            if not supplied or not secrets.compare_digest(supplied, session.get('csrf', '')):
                abort(403)
        if request.endpoint in ('login', 'static'):
            return
        if not session.get('admin') or session.get('version') != credentials.get('version'):
            if request.path.startswith('/api/') or '/api/' in request.path:
                return jsonify(error='Authentication required'), 401
            return redirect('/login')

    @app.after_request
    def headers(response):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['Referrer-Policy'] = 'same-origin'
        return response

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        error = None
        if request.method == 'POST':
            with guard:
                key = request.remote_addr
                failures = [t for t in attempts.get(key, []) if time.monotonic()-t < 900]
                attempts[key] = failures
                if len(failures) >= 8:
                    return render_template('login.html', error='تلاش‌های زیاد؛ ۱۵ دقیقه بعد دوباره امتحان کنید.', setup=False), 429
                username = request.form.get('username', '').strip()
                password = request.form.get('password', '')
                setup = 'password' not in credentials
                if setup and request.remote_addr not in ('127.0.0.1', '::1'):
                    abort(403)
                if setup and (not username or len(username)>80 or len(password)<8):
                    error = 'نام کاربری و رمز حداقل ۸ کاراکتری وارد کنید.'
                elif setup or (secrets.compare_digest(username.encode(), credentials['username'].encode()) and check_password_hash(credentials['password'], password)):
                    if setup:
                        credentials.update(username=username, password=generate_password_hash(password))
                        save()
                    session.clear()
                    session.update(admin=True, version=credentials['version'])
                    session.permanent = True
                    attempts.pop(key, None)
                    return redirect('/hub')
                else:
                    failures.append(time.monotonic())
                    error = 'نام کاربری یا رمز اشتباه است.'
        return render_template('login.html', error=error, setup='password' not in credentials)

    @app.route('/logout', methods=['POST'])
    def logout():
        session.clear()
        return redirect('/login')

    @app.route('/account', methods=['GET', 'POST'])
    def account():
        error = None
        if request.method == 'POST':
            with guard:
                if not check_password_hash(credentials['password'], request.form.get('current', '')):
                    error = 'رمز فعلی اشتباه است.'
                elif len(request.form.get('password', '')) < 8:
                    error = 'رمز جدید باید حداقل ۸ کاراکتر باشد.'
                else:
                    credentials['password'] = generate_password_hash(request.form['password'])
                    credentials['version'] += 1
                    save()
                    session.clear()
                    return redirect('/login')
        return render_template('account.html', active='/account', error=error)
