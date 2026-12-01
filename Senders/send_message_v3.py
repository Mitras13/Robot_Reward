"""Darkoob REST sender (v3). Text over REST; v2's browser session for the rest.

Recipient resolution (in order):
  1. item["chat_user_id"] (filled from config/chat_directory.csv by payamresan.py)
  2. Senders/contacts_cache.json via contact_cache (name -> username v2 found);
     cached groups/channels are sent with "entity".
  3. Not known yet: v2's directory search (_resolve_contact) in a v2 browser
     session, opened only when needed. The result is saved by v2 into
     contacts_cache and, for a person, appended to config/chat_directory.csv
     so the next batch needs no search.
A username that v2 marked deactive is never attempted.

Attachments (image/PDF/xlsx/...): the REST kit documents no upload contract
(FileUpload/SendFile are only named), so items with "image" go through v2's
tested WS upload (_SEND_IMAGE_JS/_SEND_FILE_JS) in that same v2 session,
with v2's clear_after_send.

Failure rules (user decision 1405/08/09):
  - Server certainly did NOT accept the request (HTTP 429/500/502/503, or
    urllib failed while connecting/sending): pause, then resend the SAME
    message until it goes through.
  - Delivery unknown (no response after the request was sent, 504, an
    unreadable 200 body, a v2 upload timeout): NOT replayed (could reach the
    person twice); pause 600s before the next request - v2's outage rule.
  - Permanent (406/4xx, deactive, not found, ambiguous name): no retry.
  - 401/403: abort the whole batch.
"""
import asyncio
import base64
import csv
import json
import logging
import os
import time
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from dotenv import load_dotenv
from core import runlog
from . import contact_cache

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
logger = logging.getLogger(__name__)
_next_attempt = 0.0
OUTAGE_DELAY_SECONDS = 600
_RETRY_HTTP_CODES = (429, 500, 502, 503)
_ALERT_RECIPIENTS = ('smrezvanmadani', 'msarkhosh')
_pending_alerts = {recipient: [] for recipient in _ALERT_RECIPIENTS}
_CHAT_DIRECTORY_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config', 'chat_directory.csv')


class _NotSent(Exception):
    """The server certainly did not accept the request - safe to resend."""
    def __init__(self, error, cooldown):
        super().__init__(error)
        self.cooldown = cooldown


class _V2Unavailable(RuntimeError):
    pass


class _RESTAuthorizationError(RuntimeError):
    pass


class _V2Session:
    """One lazily-opened v2 browser session (login + WS hook) reused for the
    whole batch. Never opened for a batch that only has known text recipients."""

    def __init__(self):
        self.v2 = self.loop = self.pw = self.browser = self.context = self.page = None

    def _run(self, coro):
        return self.loop.run_until_complete(coro)

    def _page(self):
        if self.v2 is None:
            try:
                from . import send_message_v2 as v2  # raises when PEZHVA_* are missing
            except Exception as exc:
                raise _V2Unavailable(f'V2 session unavailable: {exc}') from None
            self.v2, self.loop = v2, asyncio.new_event_loop()
        if self.browser is None:
            try:
                from playwright.async_api import async_playwright
                if self.pw is None:
                    self.pw = self._run(async_playwright().start())
                self.browser = self._run(self.pw.chromium.launch(headless=self.v2.HEADLESS, channel='chrome'))
            except Exception as exc:
                raise _V2Unavailable(f'V2 browser could not start: {exc}') from None
        if self.page is None:
            # v2's own rule: on login failure close pages, wait 600s, try again.
            self.context, self.page = self._run(self.v2._open_batch_session(self.browser))
        return self.page

    def resolve(self, name):
        page = self._page()
        return self._run(self.v2._resolve_contact(page, name))

    def send_file(self, contact, path, file_b64, caption, clear_after_send):
        page = self._page()
        js = self.v2._SEND_IMAGE_JS if self.v2._is_image_path(path) else self.v2._SEND_FILE_JS
        reply = self._run(page.evaluate(js, {
            'fromUsername': self.v2.USERNAME, 'toUsername': contact['Username'], 'caption': caption,
            'fileBase64': file_b64, 'fileName': os.path.basename(path),
            'isEntity': contact['IsEntity'], 'timeoutMs': 25000}))
        cleared = self._run(self.v2._clear_conversation(page, contact)) if clear_after_send else None
        return reply, cleared

    def outage(self):
        """v2's outage rule: close the page (no background reconnect), pause 600s."""
        if self.context is not None:
            try:
                self._run(self.context.close())
            except Exception:
                pass
        self.context = self.page = None
        self._run(self.v2._outage_pause())

    def close(self):
        if self.loop is None:
            return
        try:
            if self.browser is not None:
                self._run(self.browser.close())
            if self.pw is not None:
                self._run(self.pw.stop())
        except Exception:
            logger.exception('V3: closing the v2 browser session failed')
        finally:
            self.loop.close()


def _delivery(body):
    if not body.strip() or body.strip() == 'OK':
        return True, [], 'accepted_legacy', None
    data = json.loads(body)
    results = data.get('results') if isinstance(data, dict) else None
    if not isinstance(results, list) or len(results) != 1 or not isinstance(results[0], dict):
        raise ValueError('Unexpected REST response; delivery unknown')
    item = results[0]
    status = item.get('status')
    if not isinstance(status, str) or not status.strip():
        raise ValueError('Missing REST result status')
    details = []
    for source in (item, item.get('error'), data, data.get('error')):
        if isinstance(source, dict):
            for key in ('code', 'errorCode', 'message', 'reason', 'detail', 'error'):
                value = source.get(key)
                if isinstance(value, (str, int)) and value and str(value) not in details:
                    details.append(str(value))
    return status == 'sent', item.get('messageIds', []), status, ' | '.join(details)[:300] or None


def _resolve_recipient(item, cache):
    """-> (recipient, is_entity, error). (None, False, None) = not known yet."""
    recipient = str(item.get('chat_user_id') or '').strip()
    is_entity = False
    if not recipient:
        name = ' '.join(str(item.get('contact') or '').split())
        cached = cache.get(name) if name else None
        if not isinstance(cached, dict) or not cached.get('username'):
            return None, False, None
        if cached.get('is_deactive'):
            return None, False, f'Contact {cached["username"]} is deactive in contacts_cache; not attempted'
        recipient, is_entity = str(cached['username']).strip(), bool(cached.get('is_entity'))
    if any(c in recipient for c in ';\r\n'):
        return None, False, 'V3 requires one exact recipient; ";" lists are not allowed'
    if contact_cache.is_inactive_username(recipient, cache):
        return None, False, f'Contact {recipient} is deactive in contacts_cache; not attempted'
    return recipient, is_entity, None


def _remember_in_directory(panel_user_id, username):
    """Append a person found by v2's search to config/chat_directory.csv
    (utf-8-sig, read by payamresan._load_chat_directory)."""
    panel_user_id = str(panel_user_id or '').strip()
    if not panel_user_id:
        return
    try:
        with open(_CHAT_DIRECTORY_FILE, encoding='utf-8-sig', newline='') as f:
            if any((r.get('panel_user_id') or '').strip() == panel_user_id for r in csv.DictReader(f)):
                return
        mode, encoding = 'a', 'utf-8'
    except FileNotFoundError:
        mode, encoding = 'w', 'utf-8-sig'
    try:
        with open(_CHAT_DIRECTORY_FILE, mode, encoding=encoding, newline='') as f:
            writer = csv.writer(f)
            if mode == 'w':
                writer.writerow(['panel_user_id', 'chat_user_id'])
            writer.writerow([panel_user_id, username])
    except OSError:
        logger.exception('V3: could not append %s to chat_directory.csv', username)


def _search_recipient(item, cache, session, result):
    """v2 directory search for an unknown name. -> (recipient, is_entity) or None
    (result already carries the error). A failed search sent nothing, so it is
    retried after v2's outage pause."""
    name = ' '.join(str(item.get('contact') or '').split())
    if not name:
        result.update(error='No chat_user_id and no contact name', permanent_failure=True)
        return None
    while True:
        try:
            contact = session.resolve(name)
            break
        except _V2Unavailable as exc:
            result.update(error=str(exc))
            return None
        except Exception as exc:
            if isinstance(exc, LookupError) or session.v2._is_permanent_failure(exc):
                result.update(error=f'Directory search: {exc}', permanent_failure=True)
                return None
            logger.warning('V3: directory search failed (%s); retrying after outage pause', type(exc).__name__)
            session.outage()
    cache.clear()
    cache.update(contact_cache.load())
    result['known_contact'] = contact.get('FromCache', False)
    if contact.get('IsDeactive') or contact_cache.is_inactive_username(contact['Username'], cache):
        result.update(error=f'Contact {contact["Username"]} is deactive; not attempted',
                      permanent_failure=True)
        return None
    if not contact.get('IsEntity'):
        _remember_in_directory(item.get('panel_user_id') or name, contact['Username'])
    return contact['Username'], bool(contact.get('IsEntity'))


def _post(server, token, payload, result):
    """One REST attempt. Returns the cooldown before the next request; raises
    _NotSent when the server certainly did not accept it."""
    request = Request(server + '/SendMessage', data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                      headers={'Authorization': 'Bearer ' + token,
                               'Content-Type': 'application/json; charset=utf-8', 'Accept': 'application/json'},
                      method='POST')
    try:
        with urlopen(request, timeout=30) as response:
            result['http_status'] = response.status
            body = response.read()
    except HTTPError as exc:
        try:
            details = exc.read(1024).decode('utf-8', errors='replace').strip()[:300]
        except Exception:
            details = ''
        error = f'HTTP {exc.code}' + (f': {details}' if details else '')
        result.update(error=error, http_status=exc.code)
        if exc.code in _RETRY_HTTP_CODES:
            cooldown = OUTAGE_DELAY_SECONDS
            try:
                cooldown = max(cooldown, float(exc.headers.get('Retry-After', '0')))
            except (TypeError, ValueError, AttributeError):
                pass
            raise _NotSent(error, cooldown) from None
        if exc.code in (401, 403):
            # Abort the batch rather than hammer the server with an invalid token.
            result.update(error=f'خطای احراز هویت یا مجوز ارسال: {error}', status='authorization_failed')
            raise _RESTAuthorizationError(result['error']) from None
        if exc.code >= 500:  # 504 etc.: the backend may have processed it
            result.update(delivery_unknown=True)
            return OUTAGE_DELAY_SECONDS
        result['permanent_failure'] = True
        return 1.0
    except URLError as exc:
        # urllib wraps errors raised while connecting/sending the request in
        # URLError; the server never received a complete request.
        raise _NotSent(f'Connection failure: {exc.reason}', OUTAGE_DELAY_SECONDS) from None
    except (OSError, HTTPException) as exc:
        result.update(error=f'پاسخ کامل دریافت نشد ({type(exc).__name__})؛ نتیجهٔ ارسال نامشخص است.',
                      delivery_unknown=True)
        return OUTAGE_DELAY_SECONDS
    try:
        ok, ids, status, detail = _delivery(body.decode('utf-8'))
    except ValueError:
        result.update(error='پاسخ REST قابل تفسیر نبود؛ نتیجهٔ ارسال نامشخص است.', delivery_unknown=True)
        return OUTAGE_DELAY_SECONDS
    result.update(ok=ok, message_ids=ids, status=status)
    if not ok:
        result['error'] = f'وضعیت اعلام‌شده توسط REST: {status}' + (f' — {detail}' if detail else '')
        if 'NOT_PERMITTED' in result['error']:
            result['permanent_failure'] = True
    return 1.0  # At most one sequential request/second, including fast responses.


def _send_text(server, token, recipient, is_entity, caption, result):
    global _next_attempt
    max_attempts = 100
    payload = ({'body': caption, 'entity': recipient} if is_entity
               else {'body': caption, 'to': recipient, 'user': recipient})
    for attempt in range(1, max_attempts + 1):
        time.sleep(max(0, _next_attempt - time.monotonic()))
        for key in ('error', 'http_status'):
            result.pop(key, None)
        result.update(attempts=attempt, retries=attempt - 1)
        try:
            _next_attempt = time.monotonic() + _post(server, token, payload, result)
            return
        except _NotSent as exc:
            _next_attempt = time.monotonic() + exc.cooldown
            if attempt == max_attempts:
                result.update(ok=False, status='retry_exhausted',
                              error=f'ارسال پس از {attempt} تلاش ناموفق ماند. آخرین خطا: {exc}')
                return
        except _RESTAuthorizationError:
            _next_attempt = time.monotonic() + 1.0
            raise


def _queue_failure_alert(run_id, result):
    if result['ok']:
        return

    contact = result.get('contact') or result.get('to') or 'مخاطب بدون نام'
    contact = ' '.join(str(contact).split())
    if result.get('delivery_unknown'):
        summary = 'نتیجهٔ تحویل نامشخص است.'
    elif result.get('status') == 'retry_exhausted':
        summary = f'ارسال پس از {result["attempts"]} تلاش ناموفق ماند.'
    else:
        summary = 'ارسال ناموفق بود.'

    http_status = result.get('http_status') or 0
    if http_status >= 400:
        summary += f' (HTTP {http_status})'
    entry = f'{contact} — {summary} گزارش {run_id or "بدون شناسه"}، پیام {int(result["resume_key"]) + 1}'
    for pending in _pending_alerts.values():
        if entry not in pending:
            pending.append(entry)
            del pending[:-20]



def _flush_failure_alerts(server, token):
    global _next_attempt
    for recipient, pending in _pending_alerts.items():
        if not pending:
            continue
        time.sleep(max(0, _next_attempt - time.monotonic()))
        body = 'هشدار ارسال پاداش\n' + '\n'.join(pending)
        result = {}
        try:
            cooldown = _post(server, token, {'body': body, 'to': recipient, 'user': recipient}, result)
        except _NotSent as exc:
            _next_attempt = time.monotonic() + exc.cooldown
            logger.warning('V3: alert deferred for %r', recipient)
            return
        except _RESTAuthorizationError:
            _next_attempt = time.monotonic() + 1.0
            logger.warning('V3: alert authorization failed for %r (HTTP %s)', recipient, result.get('http_status'))
            return
        _next_attempt = time.monotonic() + cooldown
        # An ambiguous alert may have arrived. Avoid replaying it.
        pending.clear()
        if not result.get('ok'):
            logger.warning('V3: alert not confirmed for %r (HTTP %s): %r',
                           recipient, result.get('http_status'), result.get('error'))


def _send_attachment(session, recipient, is_entity, item, clear_after_send, result):
    contact = {'Username': recipient, 'Alias': item.get('contact') or recipient, 'IsEntity': is_entity}
    try:
        with open(item['image'], 'rb') as f:
            file_b64 = base64.b64encode(f.read()).decode()
    except OSError as exc:
        result.update(error=f'Attachment file unreadable; not sent: {exc}')
        return
    try:
        reply, cleared = session.send_file(contact, item['image'], file_b64, item.get('caption') or '',
                                           clear_after_send)
    except _V2Unavailable as exc:
        result.update(error=str(exc))
        return
    except Exception as exc:
        if session.v2._is_permanent_failure(exc):
            if not isinstance(exc, session.v2.DeactivatedContactError):
                contact_cache.mark_deactive(item.get('contact') or recipient)
            result.update(error=str(exc), permanent_failure=True)
            return
        # The upload frame may have reached the server: do not replay (v2 rule).
        result.update(error=f'Attachment delivery unknown; not replayed: {exc}', delivery_unknown=True)
        session.outage()
        return
    result.update(ok=True, status='sent', repoId=(reply or {}).get('repoId'), via='v2')
    if cleared is not None:
        result['cleared'] = cleared
        if cleared.get('ok') is False:
            session.outage()


def send_message(rendered, agents_csv_path='', num_tabs=1, clear_after_send=True,
                 run_id=None, on_result=None):
    if not rendered:
        return []
    server = os.environ.get('DARKOOB_SERVER', '').strip().rstrip('/')
    token = os.environ.get('DARKOOB_BOT_TOKEN', '').strip()
    if not server.startswith('https://') or not token:
        raise ValueError('V3 requires DARKOOB_SERVER (https://...) and DARKOOB_BOT_TOKEN in Senders/.env')
    done = runlog.resume_done_keys(run_id, 'sender.v3') if run_id else set()
    cache = contact_cache.load()
    session = _V2Session()
    results = []
    try:
        for i, item in enumerate(rendered):
            result = {'ok': False, 'resume_key': str(i), 'contact': item.get('contact'),
                      'to': item.get('chat_user_id'), 'duration_sec': 0.0}
            started = time.monotonic()
            authorization_error = None
            caption = item.get('caption') or ''
            if str(i) in done:
                result.update(ok=True, skipped=True)
            elif not caption.strip() and not item.get('image'):
                result.update(error='Empty text', permanent_failure=True)
            else:
                recipient, is_entity, error = _resolve_recipient(item, cache)
                if error:
                    result.update(error=error, permanent_failure=True)
                elif recipient is None:
                    found = _search_recipient(item, cache, session, result)
                    if found:
                        recipient, is_entity = found
                if recipient is not None:
                    result['to'] = recipient
                    if item.get('image'):
                        _send_attachment(session, recipient, is_entity, item, clear_after_send, result)
                    else:
                        try:
                            _send_text(server, token, recipient, is_entity, caption, result)
                        except _RESTAuthorizationError as exc:
                            authorization_error = exc
            result['duration_sec'] = round(time.monotonic() - started, 3)
            if not result.get('skipped'):
                if result['ok']:
                    result.update(delivery_status='unconfirmed',
                                  delivery_note='سرور ارسال را پذیرفت؛ تحویل به حساب گیرنده تأیید نشده است.')
                    logger.info('V3: run_id=%r recipient=%r status=%r — %s',
                                run_id, result['to'], result['status'], result['delivery_note'])
                else:
                    if result.get('delivery_unknown'):
                        result.setdefault('status', 'delivery_unknown')
                        result['delivery_status'] = 'unknown'
                    logger.warning('V3: run_id=%r recipient=%r status=%r http_status=%r error=%r',
                                   run_id, result['to'], result.get('status'),
                                   result.get('http_status'), result.get('error'))
            results.append(result)
            if on_result:
                on_result(result)
            if not result.get('skipped'):
                _queue_failure_alert(run_id, result)
            if authorization_error is not None:
                raise authorization_error
            if not result.get('skipped'):
                _flush_failure_alerts(server, token)
    finally:
        session.close()
    return results
