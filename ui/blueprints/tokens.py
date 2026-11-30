import secrets
from flask import Blueprint,current_app,jsonify,render_template,request,session
from ui.services import token_manager

bp=Blueprint('tokens',__name__)


@bp.get('/tokens')
def page():
    return render_template('tokens.html',active='/tokens')


@bp.route('/api/tokens',methods=['GET','POST'])
def api():
    if request.method=='GET':return jsonify(tokens=token_manager.status())
    body=request.get_json(silent=True)
    if not isinstance(body,dict):return jsonify(error='درخواست نامعتبر است.'),400
    owner=session.setdefault('csrf',secrets.token_urlsafe(32))
    try:
        operation=body.get('operation')
        if operation=='begin':result=token_manager.begin(owner,body)
        elif operation=='complete':result=token_manager.complete(owner,body)
        elif operation=='manual':
            token_manager.throttle(owner)
            key=body.get('key')
            if not isinstance(key,str) or key not in token_manager.LABELS:raise token_manager.TokenError('نوع توکن معتبر نیست.')
            result=token_manager.install(body.get('scope'),{key:body.get('token')})
        elif operation=='check':
            token_manager.throttle(owner)
            result=token_manager.check(body.get('scope'),body.get('key'))
        else:raise token_manager.TokenError('عملیات نامعتبر است.')
        if result.get('status')=='saved':
            # The existing database panel reloads metadata on its next state request.
            from ui.services import database_bridge
            database_bridge.TOKENS_DIRTY=True
            if result['scope'] in ('reward','both'):
                with current_app.config['APP_LOCK']:
                    current_app.config['APP_STATE'].setdefault('token_status',{}).update({key:True for key in result['updated']})
        return jsonify(result)
    except token_manager.TokenError as exc:
        return jsonify(error=str(exc)),400
    except OSError:
        return jsonify(error='خواندن یا ذخیرهٔ فایل توکن ناموفق بود.'),400
