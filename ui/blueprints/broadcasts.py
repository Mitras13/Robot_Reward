"""Broadcast composer, durable scheduled jobs, and legacy per-reward history."""

from flask import Blueprint, jsonify, render_template, request
from core import broadcast_jobs

from ui.services import broadcast_store

bp = Blueprint("broadcasts", __name__)

# فعلاً فقط همین دو پاداش - همونایی که کاربر صریحاً خواسته بود جدا نمایش
# داده بشن (۲۰۲۶-۰۹-۲۰). لیست ثابت عمدیه، نه پویا از رو rewards.csv - چون
# این صفحه مخصوص پیام انبوهِ این دو پاداشه، نه یه فیچر عمومی برای هر پاداشی.
TRACKED_REWARDS = [
    {"id": "padash-karshenasan-5040", "label": "شرکت 5040 (طرح ویژه پاداش رتبه‌بندی کارشناسان)"},
    {"id": "padash-tamdid-karshenasan-hamkadeh", "label": "شرکت همکده (طرح ویژه تمدید کارشناسان)"},
    # user 2026-10-07: show the Glorsion launch announcement here too
    {"id": "elan-padash-gloroshen-5040-15mehr", "label": "شرکت 5040 (اعلام پاداش ویژه ضد لک گلورشن)"},
    # user 2026-10-10: show the collection-ratio contest announcement here too
    {"id": "elan-padash-zaribvosoli-5040-18mehr", "label": "شرکت 5040 (اعلام رقابت افزایش ضریب وصولی کارشناسان)"},
    # user 2026-10-12: show the وصول کارتابلی extension announcement here too
    {"id": "elan-tamdid-padash-vosol-bastei-hamkadeh-20mehr", "label": "شرکت همکده (خبر خوب: تمدید پاداش وصول کارتابلی تا ۲۰ مهر ۱۶:۰۰)"},
]


@bp.route("/broadcasts")
def broadcasts_page():
    sections = [
        {"id": r["id"], "label": r["label"], "history": broadcast_store.list_broadcasts(r["id"])}
        for r in TRACKED_REWARDS
    ]
    return render_template("broadcasts.html", active="/broadcasts", sections=sections)


@bp.route("/api/broadcasts")
def api_broadcasts_get():
    return jsonify({
        r["id"]: broadcast_store.list_broadcasts(r["id"])
        for r in TRACKED_REWARDS
    })


@bp.get('/api/broadcast-audience/<company>')
def api_audience(company):
    try:
        return jsonify(broadcast_jobs.audience(company))
    except (ValueError, OSError) as exc:
        return jsonify(error=str(exc)), 400


@bp.route('/api/broadcast-jobs', methods=['GET', 'POST'])
def api_jobs():
    if request.method == 'GET':
        return jsonify(jobs=broadcast_jobs.list_jobs())
    try:
        return jsonify(job=broadcast_jobs.create(request.get_json(silent=True))), 201
    except (ValueError, OSError) as exc:
        return jsonify(error=str(exc)), 400


@bp.post('/api/broadcast-jobs/<identifier>/<operation>')
def api_job_action(identifier, operation):
    try:
        broadcast_jobs.action(identifier, operation)
        return jsonify(ok=True)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
