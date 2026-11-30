"""Authenticated draft and CSV preview routes. This module has no execution routes."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Blueprint, abort, current_app, redirect, render_template, request, url_for
from pandas.errors import EmptyDataError, ParserError
from werkzeug.exceptions import RequestEntityTooLarge

from ui.services import reward_draft_rules as rules

bp = Blueprint("reward_drafts", __name__, url_prefix="/settings/reward-drafts")
PREVIEW_UPLOAD_LIMIT = 256 * 1024 * 1024


def database():
    path = Path(current_app.config.get("REWARD_DRAFT_DB") or
                Path(current_app.instance_path) / "reward_drafts.sqlite3")
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS reward_drafts (
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, settings TEXT NOT NULL
    )""")
    return conn


def read_draft(conn, draft_id):
    row = conn.execute("SELECT * FROM reward_drafts WHERE id=?", (draft_id,)).fetchone()
    if row is None:
        abort(404)
    return row


def render_settings(draft_id=None):
    if draft_id is None:
        return render_editor()
    with closing(database()) as conn:
        row = read_draft(conn, draft_id)
    return render_editor(row, json.loads(row["settings"]))


def render_editor(row=None, settings=None, error=None, result=None):
    with closing(database()) as conn:
        drafts = conn.execute("SELECT id,name FROM reward_drafts ORDER BY id DESC").fetchall()
    endpoint = "reward_drafts.edit" if row else "reward_drafts.index"
    form_action = url_for(endpoint, draft_id=row["id"]) if row else url_for(endpoint)
    return render_template("settings.html", active="/settings", editing=row, settings=settings or {},
                           error=error, result=result, drafts=drafts,
                           form_action=form_action, companies=rules.COMPANIES,
                           kinds=rules.KINDS, basis=rules.BASIS, metrics=rules.METRICS,
                           tie_breaks=rules.TIE_BREAKS, work_modes=rules.WORK_MODES,
                           default_message=rules.DEFAULT_MESSAGE)


def save(row=None):
    try:
        name, settings = rules.validate_draft(request.form)
    except ValueError as error:
        return render_editor(row, rules.form_values(request.form), str(error)), 400
    payload = json.dumps(settings, ensure_ascii=False)
    with closing(database()) as conn, conn:
        if row:
            conn.execute("UPDATE reward_drafts SET name=?,settings=? WHERE id=?", (name, payload, row["id"]))
            draft_id = row["id"]
        else:
            draft_id = conn.execute("INSERT INTO reward_drafts(name,settings) VALUES(?,?)",
                                    (name, payload)).lastrowid
    return redirect(url_for("settings.settings_page", draft=draft_id, _anchor="reward-editor"), code=303)


@bp.route("", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        return save()
    return redirect(url_for("settings.settings_page", _anchor="reward-editor"))


@bp.route("/<int:draft_id>", methods=["GET", "POST"])
def edit(draft_id):
    with closing(database()) as conn:
        row = read_draft(conn, draft_id)
    if request.method == "POST":
        return save(row)
    return redirect(url_for("settings.settings_page", draft=draft_id, _anchor="reward-editor"))


@bp.post("/<int:draft_id>/preview")
def preview(draft_id):
    with closing(database()) as conn:
        row = read_draft(conn, draft_id)
    settings = json.loads(row["settings"])
    invoice = request.files.get("invoices")
    roster = request.files.get("roster")
    if not invoice or not roster:
        return render_editor(row, settings, "هر دو فایل CSV فاکتور و SaleR را انتخاب کنید."), 400
    try:
        result = rules.preview(settings, invoice.stream, roster.stream)
    except (KeyError, UnicodeError, EmptyDataError, ParserError):
        return render_editor(row, settings, "ساختار یا کدگذاری CSV با خروجی شرکت انتخاب‌شده سازگار نیست."), 400
    except ValueError as error:
        return render_editor(row, settings, str(error)), 400
    return render_editor(row, settings, result=result)


@bp.errorhandler(RequestEntityTooLarge)
def upload_too_large(error):
    with closing(database()) as conn:
        row = read_draft(conn, request.view_args["draft_id"])
    return render_editor(row, json.loads(row["settings"]),
                         "حجم مجموع فایل‌های پیش‌نمایش باید کمتر از ۲۵۶ مگابایت باشد."), 413
