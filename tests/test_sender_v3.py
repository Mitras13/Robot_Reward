"""Offline behavioral tests. No real messenger requests."""
import asyncio
import csv
import io
import json
import os
import tempfile
import types
import unittest
from unittest.mock import patch, MagicMock, AsyncMock
from urllib.error import URLError, HTTPError
from Senders import send_message_v3 as v3


class _Deactivated(Exception):
    pass


class FakeSession:
    """Stands in for v3._V2Session (no browser)."""
    instances = []

    def __init__(self):
        self.v2 = types.SimpleNamespace(
            DeactivatedContactError=_Deactivated,
            _is_permanent_failure=lambda e: isinstance(e, _Deactivated) or 'NOT_PERMITTED' in str(e))
        self.resolve_effects, self.file_effects = [], []
        self.resolved, self.files, self.outages, self.closed = [], [], 0, False
        FakeSession.instances.append(self)
        if FakeSession.setup:
            FakeSession.setup(self)

    def resolve(self, name):
        self.resolved.append(name)
        effect = self.resolve_effects.pop(0)
        if isinstance(effect, Exception):
            raise effect
        return effect

    def send_file(self, contact, path, file_b64, caption, clear_after_send):
        self.files.append((contact['Username'], path, caption))
        effect = self.file_effects.pop(0)
        if isinstance(effect, Exception):
            raise effect
        return effect

    def outage(self):
        self.outages += 1

    def close(self):
        self.closed = True


class V3Tests(unittest.TestCase):
    def setUp(self):
        alerts = patch.object(v3, '_pending_alerts', {})
        alerts.start()
        self.addCleanup(alerts.stop)
        self.env = patch.dict(os.environ, {'DARKOOB_SERVER': 'https://example.test', 'DARKOOB_BOT_TOKEN': 'test'})
        self.env.start()
        v3._next_attempt = 0
        self.cache_data = {
            'person': {'username': 'p.user', 'is_entity': False},
            'group': {'username': 'GROUPKEY', 'is_entity': True},
            'gone': {'username': 'old.user', 'is_entity': False, 'is_deactive': True}}
        self.cache = patch.object(v3.contact_cache, 'load', side_effect=lambda: dict(self.cache_data))
        self.cache.start()
        self.tmp = tempfile.TemporaryDirectory()
        self.directory = os.path.join(self.tmp.name, 'chat_directory.csv')
        with open(self.directory, 'w', encoding='utf-8-sig', newline='') as f:
            f.write('panel_user_id,chat_user_id\r\nold,old.id\r\n')
        self.dir_patch = patch.object(v3, '_CHAT_DIRECTORY_FILE', self.directory)
        self.dir_patch.start()
        FakeSession.instances, FakeSession.setup = [], None
        self.session_patch = patch.object(v3, '_V2Session', FakeSession)
        self.session_patch.start()
        self.sleep = patch.object(v3.time, 'sleep')
        self.sleep_mock = self.sleep.start()
        self.files = {}
        for name in ('report.pdf', 'r.xlsx', 'r.png'):
            self.files[name] = os.path.join(self.tmp.name, name)
            open(self.files[name], 'wb').write(b'data')

    def tearDown(self):
        for p in (self.env, self.cache, self.dir_patch, self.session_patch, self.sleep):
            p.stop()
        self.tmp.cleanup()

    def _ok_response(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"results":[{"status":"sent"}]}'
        return response

    def _directory_rows(self):
        with open(self.directory, encoding='utf-8-sig', newline='') as f:
            return [(r['panel_user_id'], r['chat_user_id']) for r in csv.DictReader(f)]

    # --- recipients -------------------------------------------------------
    def test_text_payload_and_success(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"results":[{"status":"sent","messageIds":["x"]}]}'
        with patch.object(v3, 'urlopen', return_value=response) as request:
            result = v3.send_message([{'contact': 'name', 'chat_user_id': 'exact', 'caption': 'hello'}])
        self.assertEqual(json.loads(request.call_args.args[0].data), {'body': 'hello', 'to': 'exact', 'user': 'exact'})
        self.assertTrue(result[0]['ok'])
        self.assertFalse(FakeSession.instances[0].resolved)

    def test_cache_fallback_person_and_group(self):
        with patch.object(v3, 'urlopen', return_value=self._ok_response()) as request:
            result = v3.send_message([{'contact': ' person ', 'caption': 'a'}, {'contact': 'group', 'caption': 'b'}])
        bodies = [json.loads(c.args[0].data) for c in request.call_args_list]
        self.assertEqual(bodies, [{'body': 'a', 'to': 'p.user', 'user': 'p.user'}, {'body': 'b', 'entity': 'GROUPKEY'}])
        self.assertEqual([r['to'] for r in result], ['p.user', 'GROUPKEY'])

    def test_unknown_name_searched_once_saved_to_directory(self):
        def setup(s):
            s.resolve_effects = [{'Username': 'new.user', 'Alias': 'New', 'IsEntity': False, 'FromCache': False}]
            self.cache_data['New Person'] = {'username': 'new.user', 'is_entity': False}  # v2 saves into cache
        FakeSession.setup = setup
        with patch.object(v3, 'urlopen', return_value=self._ok_response()) as request:
            result = v3.send_message([{'contact': 'New Person', 'panel_user_id': 'New Person', 'caption': 'a'},
                                      {'contact': 'New Person', 'caption': 'b'}])
        session = FakeSession.instances[0]
        self.assertEqual(session.resolved, ['New Person'])  # second item comes from the refreshed cache
        self.assertEqual(request.call_count, 2)
        self.assertTrue(all(r['ok'] and r['to'] == 'new.user' for r in result))
        self.assertIn(('New Person', 'new.user'), self._directory_rows())
        self.assertTrue(session.closed)

    def test_search_not_found_is_permanent(self):
        FakeSession.setup = lambda s: setattr(s, 'resolve_effects', [LookupError('not found')])
        with patch.object(v3, 'urlopen') as request:
            result = v3.send_message([{'contact': 'Nobody', 'caption': 'a'}])
        request.assert_not_called()
        self.assertTrue(result[0]['permanent_failure'])

    def test_search_outage_retried_after_pause(self):
        FakeSession.setup = lambda s: setattr(s, 'resolve_effects', [
            TimeoutError('ws'), {'Username': 'x', 'Alias': 'x', 'IsEntity': False}])
        with patch.object(v3, 'urlopen', return_value=self._ok_response()):
            result = v3.send_message([{'contact': 'Someone', 'caption': 'a'}])
        self.assertEqual(FakeSession.instances[0].outages, 1)
        self.assertTrue(result[0]['ok'])

    def test_deactive_never_sends(self):
        with patch.object(v3, 'urlopen') as request:
            result = v3.send_message([{'contact': 'gone', 'caption': 'a'}, {'chat_user_id': 'OLD.user', 'caption': 'a'}])
        request.assert_not_called()
        self.assertTrue(all(x['permanent_failure'] for x in result))

    def test_inactive_search_result_is_not_saved_or_sent(self):
        FakeSession.setup = lambda session: session.resolve_effects.append({
            'Username': 'inactive.user', 'Alias': 'Inactive', 'IsDeactive': True,
            'IsEntity': False,
        })
        with patch.object(v3, 'urlopen') as request:
            result, = v3.send_message([{'contact': 'Inactive', 'caption': 'hello'}])
        request.assert_not_called()
        self.assertTrue(result['permanent_failure'])
        self.assertNotIn(('Inactive', 'inactive.user'), self._directory_rows())

    def test_invalid_items_never_send(self):
        with patch.object(v3, 'urlopen') as request:
            result = v3.send_message([{'image': 'x.png'}, {'caption': 'hello'}, {'chat_user_id': 'a;b', 'caption': 'hello'},
                                      {'chat_user_id': 'a', 'caption': ' '}])
        request.assert_not_called()
        self.assertTrue(all(not x['ok'] for x in result))

    # --- retry rules ------------------------------------------------------
    def test_connection_failure_resends_same_message(self):
        with patch.object(v3, 'urlopen', side_effect=[URLError('offline'), self._ok_response(), self._ok_response()]) as request:
            result = v3.send_message([{'chat_user_id': 'a', 'caption': 'hello'}, {'chat_user_id': 'b', 'caption': 'hi'}])
        recipients = [json.loads(c.args[0].data)['to'] for c in request.call_args_list]
        self.assertEqual(recipients, ['a', 'a', 'b'])
        self.assertGreater(self.sleep_mock.call_args_list[1].args[0], 599)
        self.assertTrue(result[0]['ok'])
        self.assertEqual(result[0]['retries'], 1)
        self.assertNotIn('error', result[0])

    def test_429_and_503_resend_same_message(self):
        errors = [HTTPError('url', 429, 'busy', {'Retry-After': '900'}, io.BytesIO()),
                  HTTPError('url', 503, 'down', {}, io.BytesIO())]
        with patch.object(v3, 'urlopen', side_effect=errors + [self._ok_response()]) as request:
            result = v3.send_message([{'chat_user_id': 'a', 'caption': 'hello'}])
        self.assertEqual(request.call_count, 3)
        self.assertGreater(self.sleep_mock.call_args_list[1].args[0], 899)
        self.assertTrue(result[0]['ok'])

    def test_unknown_delivery_not_replayed_and_waits_600(self):
        with patch.object(v3, 'urlopen', side_effect=[TimeoutError(), self._ok_response()]) as request:
            result = v3.send_message([{'chat_user_id': 'a', 'caption': 'hello'}, {'chat_user_id': 'b', 'caption': 'hi'}])
        recipients = [json.loads(c.args[0].data)['to'] for c in request.call_args_list]
        self.assertEqual(recipients, ['a', 'b'])
        self.assertGreater(self.sleep_mock.call_args_list[1].args[0], 599)
        self.assertTrue(result[0]['delivery_unknown'])
        self.assertTrue(result[1]['ok'])

    def test_504_not_replayed(self):
        with patch.object(v3, 'urlopen', side_effect=HTTPError('url', 504, 'gw', {}, io.BytesIO())) as request:
            result = v3.send_message([{'chat_user_id': 'a', 'caption': 'hello'}])
        self.assertEqual(request.call_count, 1)
        self.assertTrue(result[0]['delivery_unknown'])

    def test_http_406_is_permanent_with_details(self):
        err = HTTPError('url', 406, 'bad', {}, io.BytesIO(b'recipient not found'))
        with patch.object(v3, 'urlopen', side_effect=err):
            result = v3.send_message([{'chat_user_id': 'a', 'caption': 'hello'}])
        self.assertTrue(result[0]['permanent_failure'])
        self.assertIn('recipient not found', result[0]['error'])

    def test_auth_failure_aborts(self):
        with patch.object(v3, 'urlopen', side_effect=HTTPError('url', 401, 'unauthorized', {}, io.BytesIO())):
            with self.assertRaises(RuntimeError):
                v3.send_message([{'chat_user_id': 'a', 'caption': 'hello'}])
        self.assertTrue(FakeSession.instances[0].closed)

    def test_resume_skips_network(self):
        with patch.object(v3.runlog, 'resume_done_keys', return_value={'0'}), patch.object(v3, 'urlopen') as request:
            self.assertTrue(v3.send_message([{}], run_id='test')[0]['skipped'])
        request.assert_not_called()

    # --- attachments ------------------------------------------------------
    def test_attachment_goes_through_v2_not_rest(self):
        FakeSession.setup = lambda s: setattr(s, 'file_effects', [({'repoId': 'r1'}, {'attempted': True, 'ok': True})])
        with patch.object(v3, 'urlopen') as request:
            result = v3.send_message([{'contact': 'person', 'image': self.files['report.pdf'], 'caption': 'cap'}])
        request.assert_not_called()
        self.assertEqual(FakeSession.instances[0].files, [('p.user', self.files['report.pdf'], 'cap')])
        self.assertTrue(result[0]['ok'])
        self.assertEqual(result[0]['via'], 'v2')

    def test_attachment_timeout_not_replayed_pauses(self):
        FakeSession.setup = lambda s: setattr(s, 'file_effects', [TimeoutError('upload')])
        result = v3.send_message([{'chat_user_id': 'a', 'image': self.files['r.xlsx'], 'caption': ''}])
        self.assertTrue(result[0]['delivery_unknown'])
        self.assertEqual(FakeSession.instances[0].outages, 1)
        self.assertEqual(len(FakeSession.instances[0].files), 1)

    def test_attachment_not_permitted_is_permanent(self):
        FakeSession.setup = lambda s: setattr(s, 'file_effects', [RuntimeError('NOT_PERMITTED')])
        with patch.object(v3.contact_cache, 'mark_deactive') as mark:
            result = v3.send_message([{'contact': 'person', 'image': self.files['r.png'], 'caption': ''}])
        self.assertTrue(result[0]['permanent_failure'])
        mark.assert_called_once_with('person')

    def test_missing_attachment_file_not_sent(self):
        result = v3.send_message([{'chat_user_id': 'a', 'image': os.path.join(self.tmp.name, 'none.pdf'), 'caption': ''}])
        self.assertFalse(result[0]['ok'])
        self.assertFalse(FakeSession.instances[0].files)

    def test_response_validation(self):
        self.assertTrue(v3._delivery('OK')[0])
        self.assertFalse(v3._delivery('{"results":[{"status":"failed"}]}')[0])
        with self.assertRaises(ValueError):
            v3._delivery('{}')


class V2OutageTests(unittest.TestCase):
    def test_explicit_inactive_id_is_blocked_before_v2_search(self):
        with patch.dict(os.environ, {'PEZHVA_USERNAME': 'test', 'PEZHVA_PASSWORD': 'test'}):
            from Senders import send_message_v2 as v2
        cache = {'old alias': {'username': 'inactive.user', 'is_deactive': True}}
        with patch.object(v2.contact_cache, 'load', return_value=cache):
            with self.assertRaises(v2.DeactivatedContactError):
                asyncio.run(v2._resolve_contact_for_rendered_item(None, {
                    'chat_user_id': 'INACTIVE.USER', 'contact': 'new alias',
                }))

    def test_explicit_inactive_id_does_not_open_v1_chat(self):
        from Senders import send_message as v1

        cache = {'old alias': {'username': 'inactive.user', 'is_deactive': True}}
        with patch.object(v1.contact_cache, 'load', return_value=cache), \
                patch.object(v1, 'open_chat', new=AsyncMock()) as open_chat, \
                patch.object(v1, 'INTERVAL_SECONDS', 0):
            result, = asyncio.run(v1.process_contact_group(None, 'new alias', [
                {'caption': 'hello', 'chat_user_id': 'INACTIVE.USER'},
            ]))
        open_chat.assert_not_called()
        self.assertFalse(v1._normalize_result(result)['ok'])

    def test_failed_login_closes_context_and_waits(self):
        with patch.dict(os.environ, {'PEZHVA_USERNAME': 'test', 'PEZHVA_PASSWORD': 'test'}):
            from Senders import send_message_v2 as v2
        browser = MagicMock()
        context = MagicMock(); context.close = AsyncMock(); browser.contexts = [context]
        with patch.object(v2, '_open_session', new=AsyncMock(side_effect=[RuntimeError('offline'), ('context', 'page')])), \
                patch.object(v2.asyncio, 'sleep', new=AsyncMock()) as sleep:
            self.assertEqual(asyncio.run(v2._open_batch_session(browser)), ('context', 'page'))
        sleep.assert_awaited_once_with(600)
        context.close.assert_awaited_once()


if __name__ == '__main__':
    unittest.main()
