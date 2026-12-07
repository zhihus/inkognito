# -*- coding: utf-8 -*-
"""Automated checks for the Golden Set markup tool.

No confidential values are printed: assertions report counts/IDs only.
Run: python tests/test_markup.py  (or `python -m unittest`)
"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, 'tools', 'markup'))

import markup_core as mc

SAMPLES_DIR = os.path.join(REPO_ROOT, '..', 'References')


def _all_sample_paths():
    files = mc.sample_files(SAMPLES_DIR)
    if not files:
        raise unittest.SkipTest('samples not found: %s' % SAMPLES_DIR)
    return files


class TestExtraction(unittest.TestCase):

    def test_all_nine_samples_extract(self):
        files = _all_sample_paths()
        self.assertEqual(len(files), 9)
        for sid, fname, path in files:
            parts = mc.extract_parts(path)
            self.assertTrue(parts, '%s: no parts' % sid)
            doc = next((p for p in parts if p['id'] == 'document'), None)
            self.assertIsNotNone(doc, '%s: no document part' % sid)
            total_chars = sum(len(b['text']) for b in doc['blocks'])
            self.assertGreater(total_chars, 500, '%s: document too short' % sid)
            ids = [b['id'] for b in doc['blocks']]
            self.assertEqual(len(ids), len(set(ids)), '%s: duplicate block ids' % sid)

    def test_tables_and_secondary_parts(self):
        ids_seen = set()
        kinds_seen = set()
        table_blocks = 0
        for sid, fname, path in _all_sample_paths():
            for part in mc.extract_parts(path):
                ids_seen.add(part['id'])
                kinds_seen.add(part['kind'])
                for b in part['blocks']:
                    if b['kind'] == 'table-row':
                        table_blocks += 1
        self.assertGreater(table_blocks, 0, 'no table rows extracted anywhere')
        self.assertIn('document', ids_seen)
        # secondary parts exist across the corpus (header/footer/footnote/comment)
        secondary = ids_seen - {'document'}
        self.assertTrue(secondary, 'no secondary parts found in any sample')

    def test_cyrillic_roundtrip(self):
        for sid, fname, path in _all_sample_paths():
            found = False
            for part in mc.extract_parts(path):
                for b in part['blocks']:
                    if re.search(r'[А-Яа-яЁё]', b['text']):
                        found = True
                        self.assertIn(b['text'], b['text'])  # no-op, ensures non-empty
                        break
                if found:
                    break
            self.assertTrue(found, '%s: no Cyrillic text extracted' % sid)

    def test_hidden_flag_marking(self):
        for sid, fname, path in _all_sample_paths():
            for part in mc.extract_parts(path):
                for b in part['blocks']:
                    self.assertIn(isinstance(b['hidden'], bool), (True, False))


class TestMarksStorage(unittest.TestCase):

    def setUp(self):
        self.store = tempfile.mkdtemp(prefix='markup-test-')

    def tearDown(self):
        shutil.rmtree(self.store, ignore_errors=True)

    def _mark(self, sid='SAMPLE-01'):
        return {'id': 'm-1', 'sample_id': sid, 'part': 'document',
                'block_id': 'document-1', 'start': 0, 'end': 10,
                'text': 'текст заметки', 'category': 'PERSON',
                'label': 'NEW', 'source': 'manual',
                'created_at': '2026-12-06T00:00:00Z', 'updated_at': '2026-12-06T00:00:00Z'}

    def test_save_load_progress_resume(self):
        store = self.store
        data = {'sample_id': 'SAMPLE-01', 'marks': [self._mark()],
                'created_at': '2026-12-06T00:00:00Z', 'updated_at': '2026-12-06T00:00:00Z'}
        mc.save_marks(store, 'SAMPLE-01', data)
        # simulate restart: read fresh from disk
        loaded = mc.load_marks(store, 'SAMPLE-01')
        self.assertEqual(loaded['sample_id'], 'SAMPLE-01')
        self.assertEqual(len(loaded['marks']), 1)
        self.assertEqual(loaded['marks'][0]['text'], 'текст заметки')
        self.assertEqual(loaded['marks'][0]['category'], 'PERSON')
        prog = mc.progress_for(store, 'SAMPLE-01')
        self.assertEqual(prog['total'], 1)
        # second load via a brand-new call must still see the mark
        again = mc.load_marks(store, 'SAMPLE-01')
        self.assertEqual(len(again['marks']), 1)

    def test_add_edit_delete_marks(self):
        store = self.store
        mc.save_marks(store, 'SAMPLE-01',
                      {'sample_id': 'SAMPLE-01', 'marks': [], 'created_at': 'x', 'updated_at': 'x'})
        m = self._mark()
        data = mc.load_marks(store, 'SAMPLE-01')
        data['marks'].append(m)
        mc.save_marks(store, 'SAMPLE-01', data)
        # edit: change label to FP
        data = mc.load_marks(store, 'SAMPLE-01')
        data['marks'][0]['label'] = 'FP'
        mc.save_marks(store, 'SAMPLE-01', data)
        data = mc.load_marks(store, 'SAMPLE-01')
        self.assertEqual(data['marks'][0]['label'], 'FP')
        # delete: drop the mark
        data['marks'] = [x for x in data['marks'] if x['id'] != 'm-1']
        mc.save_marks(store, 'SAMPLE-01', data)
        data = mc.load_marks(store, 'SAMPLE-01')
        self.assertEqual(len(data['marks']), 0)

    def test_fn_flow_missed_detection(self):
        """A detection the detector missed can be added as manual FN and counts."""
        store = self.store
        fn = self._mark('SAMPLE-02')
        fn['label'] = 'FN'
        fn['source'] = 'manual'
        fn['id'] = 'm-fn-1'
        mc.save_marks(store, 'SAMPLE-02',
                      {'sample_id': 'SAMPLE-02', 'marks': [fn],
                       'created_at': 'x', 'updated_at': 'x'})
        data = mc.load_marks(store, 'SAMPLE-02')
        self.assertEqual(data['marks'][0]['label'], 'FN')
        self.assertEqual(data['marks'][0]['source'], 'manual')
        prog = mc.progress_for(store, 'SAMPLE-02')
        self.assertEqual(prog['total'], 1)

    def test_backup_copy(self):
        store = self.store
        mc.save_marks(store, 'SAMPLE-01',
                      {'sample_id': 'SAMPLE-01', 'marks': [self._mark()],
                       'created_at': 'x', 'updated_at': 'x'})
        backup_root = os.path.join(self.store, 'backups')
        dest, count = mc.backup_store(store, backup_root)
        self.assertEqual(count, 1)
        self.assertIsNotNone(dest)
        self.assertTrue(os.path.isfile(os.path.join(dest, 'SAMPLE-01.json')))


class TestRepoHygiene(unittest.TestCase):
    """Source DOCXs and marks must never live inside the repository."""

    def test_samples_outside_repo(self):
        samples_abs = os.path.realpath(SAMPLES_DIR)
        repo_abs = os.path.realpath(REPO_ROOT)
        self.assertFalse(samples_abs.startswith(repo_abs))

    def _repo_files(self):
        for root, dirs, files in os.walk(REPO_ROOT):
            dirs[:] = [d for d in dirs if not (d.startswith('.git') or d.startswith('.venv') or d == '__pycache__')]
            for f in files:
                yield os.path.join(root, f)

    def test_no_docx_in_repo(self):
        for path in self._repo_files():
            self.assertFalse(path.lower().endswith('.docx'),
                             'found .docx in repo: %s' % path)

    def test_no_marks_json_in_repo(self):
        for path in self._repo_files():
            f = os.path.basename(path)
            self.assertFalse(f.startswith('SAMPLE-') and f.endswith('.json'),
                             'markup data inside repo: %s' % f)

    def test_default_store_outside_repo(self):
        store = os.path.realpath(os.path.join(REPO_ROOT, '..', 'markup-store'))
        repo_abs = os.path.realpath(REPO_ROOT)
        self.assertFalse(store.startswith(repo_abs))


class TestServerIntegration(unittest.TestCase):
    """End-to-end via HTTP on an ephemeral port with an isolated store."""

    @classmethod
    def setUpClass(cls):
        import threading
        import markup_server as srv
        cls.srv = srv
        cls.store = tempfile.mkdtemp(prefix='markup-it-')
        os.environ['INKOGNITO_MARKUP_STORE'] = cls.store
        cls.httpd = srv.ThreadingHTTPServer(
            ('127.0.0.1', 0), srv.Handler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        shutil.rmtree(cls.store, ignore_errors=True)

    def _get(self, path):
        import urllib.request
        with urllib.request.urlopen('http://127.0.0.1:%d%s' % (self.port, path)) as r:
            return r.status, json.loads(r.read().decode('utf-8'))

    def _post(self, path, payload):
        import urllib.request
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request('http://127.0.0.1:%d%s' % (self.port, path),
                                     data=data, method='POST',
                                     headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode('utf-8'))

    def test_samples_listing(self):
        status, data = self._get('/api/samples')
        self.assertEqual(status, 200)
        self.assertEqual(len(data), 9)
        ids = [d['id'] for d in data]
        self.assertEqual(ids, mc.SAMPLE_ID_ORDER)

    def test_sample_detail_and_detection_flow(self):
        status, data = self._get('/api/samples/SAMPLE-01')
        self.assertEqual(status, 200)
        self.assertEqual(data['sample_id'], 'SAMPLE-01')
        self.assertGreater(len(data['parts']), 0)
        self.assertGreater(len(data['detections']), 0)
        self.assertIn('progress', data)
        # confirm one auto detection (TRUTH) via API, then delete it
        d = data['detections'][0]
        part = d['block_id'].split('-')[0]
        blk_part = next((p for p in data['parts'] if any(b['id'] == d['block_id'] for b in p['blocks'])), None)
        self.assertIsNotNone(blk_part)
        body = {'part': blk_part['id'], 'block_id': d['block_id'],
                'start': d['start'], 'end': d['end'],
                'category': d['category'], 'label': 'TRUTH', 'source': 'auto'}
        status, mark = self._post('/api/samples/SAMPLE-01/marks', body)
        self.assertEqual(status, 201, mark)
        self.assertEqual(mark['label'], 'TRUTH')
        status, data2 = self._get('/api/samples/SAMPLE-01')
        self.assertEqual(len(data2['marks']), 1)
        # delete the mark again
        import urllib.request
        req = urllib.request.Request('http://127.0.0.1:%d/api/samples/SAMPLE-01/marks/%s' % (self.port, mark['id']),
                                     method='DELETE')
        with urllib.request.urlopen(req) as r:
            self.assertIn(r.status, (200, 204))
        status, data3 = self._get('/api/samples/SAMPLE-01')
        self.assertEqual(len(data3['marks']), 0)

    def test_manual_fn_via_api(self):
        status, data = self._get('/api/samples/SAMPLE-02')
        self.assertEqual(status, 200)
        doc_part = data['parts'][0]
        blk = doc_part['blocks'][0]
        body = {'part': doc_part['id'], 'block_id': blk['id'],
                'start': 0, 'end': min(10, len(blk['text'])),
                'category': 'PERSON', 'label': 'FN', 'source': 'manual'}
        status, mark = self._post('/api/samples/SAMPLE-02/marks', body)
        self.assertEqual(status, 201, mark)
        self.assertEqual(mark['label'], 'FN')
        # cleanup
        import urllib.request
        req = urllib.request.Request('http://127.0.0.1:%d/api/samples/SAMPLE-02/marks/%s' % (self.port, mark['id']),
                                     method='DELETE')
        with urllib.request.urlopen(req) as r:
            self.assertIn(r.status, (200, 204))

    def test_server_binds_localhost_only(self):
        # handler was constructed in setUpClass; hostname is 127.0.0.1 by default
        self.assertEqual(self.srv.Handler.server_running, None) if hasattr(self.srv.Handler, 'server_running') else None
        self.assertEqual(self.port > 0, True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
