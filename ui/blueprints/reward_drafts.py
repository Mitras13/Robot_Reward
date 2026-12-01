"""Authenticated manual reward editing and CSV preview routes."""
import json
from contextlib import closing
from hashlib import sha256

from flask import Blueprint, abort, current_app, redirect, render_template, request, url_for
from pandas.errors import EmptyDataError, ParserError
from werkzeug.exceptions import RequestEntityTooLarge

from core import manual_rewards, reward_runner, slot_log
from Senders import payamresan
from ui.services import reward_draft_rules as rules

bp = Blueprint("reward_drafts", __name__, url_prefix="/settings/reward-drafts")
PREVIEW_UPLOAD_LIMIT = 256 * 1024 * 1024


def database():
    return manual_rewards.connect(current_app.config.get("REWARD_DRAFT_DB"))


def read_draft(conn, draft_id):
    row = conn.execute("SELECT * FROM reward_drafts WHERE id=?", (draft_id,)).fetchone()
    if row is None:
        abort(404)
    return row


def edit_version(row):
    return sha256(f"{row['name']}\n{row['settings']}".encode("utf-8")).hexdigest()


def render_settings(draft_id=None, saved=False):
    if draft_id is None:
        return render_editor()
    with closing(database()) as conn:
        row = read_draft(conn, draft_id)
    return render_editor(row, json.loads(row["settings"]), saved=saved)


def render_editor(row=None, settings=None, error=None, result=None, saved=False):
    drafts = sorted(manual_rewards.list_rewards(current_app.config.get("REWARD_DRAFT_DB")),
                    key=lambda draft: draft["draft_id"], reverse=True)
    if any(draft["enabled"] for draft in drafts):
        now = manual_rewards.tehran_now()
        attempted = slot_log.load_today(now)
        for draft in drafts:
            draft["finished"] = draft["enabled"] and reward_runner.is_finished(draft, now, attempted)
    finished = row is not None and any(
        draft["draft_id"] == row["id"] and draft.get("finished") for draft in drafts
    )
    if finished and error is None:
        settings = {**settings, "enabled": False}
    endpoint = "reward_drafts.edit" if row else "reward_drafts.index"
    form_action = url_for(endpoint, draft_id=row["id"]) if row else url_for(endpoint)
    return render_template("settings.html", active="/settings", editing=row, settings=settings or {},
                           error=error, result=result, drafts=drafts,
                           saved=saved, finished=finished,
                           edit_version=edit_version(row) if row else "",
                           report_contacts=sorted(payamresan._load_chat_directory()),
                           form_action=form_action, companies=rules.COMPANIES,
                           kinds=rules.KINDS, basis=rules.BASIS, metrics=rules.METRICS,
                           tie_breaks=rules.TIE_BREAKS, work_modes=rules.WORK_MODES,
                           default_message=rules.DEFAULT_MESSAGE)


def save(row=None):
    form = request.form.copy()
    action = form.get("save_action")
    if action in ("draft", "activate"):
        form["enabled"] = "1" if action == "activate" else ""
    activating = form.get("enabled") == "1"
    if row and form.get("edit_version") and form["edit_version"] != edit_version(row):
        return render_editor(row, rules.form_values(form),
                             "پاداش هم‌زمان در صفحه‌ای دیگر تغییر کرده است. تغییرات را بررسی کنید و دوباره ذخیره کنید."), 409
    try:
        name, settings = rules.validate_draft(form)
        directory = (payamresan._load_chat_directory()
                     if form.get("send_mode") in ("report", "both") else {})
        settings.update(rules.validate_delivery(form, directory, activating=activating))
        previous = json.loads(row["settings"]) if row else None
        settings.update(rules.validate_schedule(form, settings, manual_rewards.tehran_now(), previous))
    except ValueError as error:
        current_app.logger.info("Reward draft %s not saved: %.250s", row["id"] if row else "new", str(error))
        return render_editor(row, rules.form_values(form), str(error)), 400
    payload = json.dumps(settings, ensure_ascii=False)
    conflict = None
    with closing(database()) as conn, conn:
        if row:
            updated = conn.execute(
                "UPDATE reward_drafts SET name=?,settings=? WHERE id=? AND name=? AND settings=?",
                (name, payload, row["id"], row["name"], row["settings"]),
            ).rowcount
            if not updated:
                conflict = read_draft(conn, row["id"])
            draft_id = row["id"]
        else:
            draft_id = conn.execute("INSERT INTO reward_drafts(name,settings) VALUES(?,?)",
                                    (name, payload)).lastrowid
    if conflict is not None:
        return render_editor(conflict, rules.form_values(form),
                             "پاداش هم‌زمان تغییر کرده است. تغییرات را بررسی کنید و دوباره ذخیره کنید."), 409
    return redirect(url_for("settings.settings_page", draft=draft_id, saved=1, _anchor="reward-editor"), code=303)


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
    if "draft_id" not in request.view_args:
        return render_editor(error="حجم درخواست بیش از حد مجاز است."), 413
    with closing(database()) as conn:
        row = read_draft(conn, request.view_args["draft_id"])
    return render_editor(row, json.loads(row["settings"]),
                         "حجم مجموع فایل‌های پیش‌نمایش باید کمتر از ۲۵۶ مگابایت باشد."), 413
