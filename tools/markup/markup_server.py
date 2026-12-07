# -*- coding: utf-8 -*-
"""Local-only web server for the Inkognito Golden Set markup tool.

Serves the single-page UI and the JSON API for reviewing samples by anonymized
ID and recording marks. Binds to 127.0.0.1 only. Never prints confidential
text to logs — only anonymized sample IDs / paths are logged.
"""
import json, os, sys, time, argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import markup_core

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_SAMPLES = os.path.join(REPO_ROOT, '..', 'References')
DEFAULT_STORE = os.path.join(REPO_ROOT, '..', 'markup-store')
UI_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.html')


def store_dir():
    return os.environ.get('INKOGNITO_MARKUP_STORE') or DEFAULT_STORE


def samples_dir():
    return os.environ.get('INKOGNITO_MARKUP_SAMPLES') or DEFAULT_SAMPLES


def _json_response(handler, status, data):
    blob = json.dumps(data, ensure_ascii=False).encode('utf-8')
    handler.send_response(status)
    handler.send_header('Content-Type', 'application/json; charset=utf-8')
    handler.send_header('Content-Length', str(len(blob)))
    handler.end_headers()
    if status != 204:
        handler.wfile.write(blob)


def _read_json_body(handler):
    n = int(handler.headers.get('Content-Length') or 0)
    if n <= 0:
        return {}
    try:
        return json.loads(handler.rfile.read(n).decode('utf-8'))
    except Exception:
        return {}


class Handler(BaseHTTPRequestHandler):
    server_version = 'InkognitoMarkup/1.0'
    protocol_version = 'HTTP/1.1'

    def log_message(self, fmt, *args):
        sys.stderr.write('%s %s\n' % (self.address_string(), fmt % args))

    def _route(self):
        p = urlparse(self.path).path.rstrip('/')
        return p or '/'

    def _find_sample(self, sample_id):
        for sid, fname, path in markup_core.sample_files(samples_dir()):
            if sid == sample_id:
                return sid, fname, path
        return None, None, None

    def do_GET(self):
        path = self._route()
        if path == '/':
            try:
                with open(UI_PATH, 'rb') as f:
                    blob = f.read()
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(blob)))
                self.end_headers()
                self.wfile.write(blob)
            except Exception:
                self.send_error(500, 'UI not found')
            return
        if path == '/api/samples':
            out = []
            for sid, fname, _ in markup_core.sample_files(samples_dir()):
                prog = markup_core.progress_for(store_dir(), sid)
                out.append({'id': sid, 'progress': prog})
            return _json_response(self, 200, out)
        parts = path.split('/')
        if len(parts) == 4 and parts[1] == 'api' and parts[2] == 'samples':
            sid = parts[3]
            found_sid, fname, path_ = self._find_sample(sid)
            if not found_sid:
                return _json_response(self, 404, {'error': 'unknown sample'})
            marks_data = markup_core.load_marks(store_dir(), sid)
            parts_list = markup_core.extract_parts(path_)
            dects = []
            for part in parts_list:
                text, block_ranges = markup_core.part_text_with_offsets(part)
                spans = markup_core.detect_email_phone(text)
                try:
                    spans += markup_core.detect_persons(text)
                except Exception:
                    pass
                for s in spans:
                    for bid, bs, be in block_ranges:
                        if s['end'] <= bs or s['start'] >= be:
                            continue
                        cs = max(s['start'], bs)
                        ce = min(s['end'], be)
                        dects.append({
                            'part': part['id'], 'block_id': bid,
                            'start': cs - bs, 'end': ce - bs,
                            'text': text[cs:ce],
                            'category': s['category'], 'source': 'auto',
                            'label': 'NEW',
                        })
                        break
            reviewed_auto = sum(1 for m in marks_data['marks']
                                if m.get('source') == 'auto'
                                and m.get('label') in ('TRUTH', 'FP'))
            auto_remaining = sum(1 for d in dects if not any(
                m.get('part') == d['part'] and m.get('block_id') == d['block_id']
                and m.get('start') == d['start'] and m.get('end') == d['end']
                for m in marks_data['marks']))
            manual = [m for m in marks_data['marks'] if m.get('source') != 'auto']
            manual_reviewed = sum(1 for m in manual
                                  if m.get('label') in ('TRUTH', 'FP'))
            work_total = len(dects) + len(manual)
            work_reviewed = reviewed_auto + manual_reviewed
            pct = 0 if work_total == 0 else round(100 * work_reviewed / work_total)
            progress = {'total': work_total, 'reviewed': work_reviewed, 'pct': pct,
                        'auto_total': len(dects), 'auto_remaining': auto_remaining,
                        'manual_total': len(manual)}
            return _json_response(self, 200, {
                'sample_id': sid,
                'progress': progress,
                'parts': parts_list,
                'detections': dects,
                'marks': marks_data['marks'],
            })
        if len(parts) == 5 and parts[1] == 'api' and parts[2] == 'samples' and parts[4] == 'progress':
            return _json_response(self, 200, markup_core.progress_for(store_dir(), parts[3]))
        return _json_response(self, 404, {'error': 'not found'})

    def do_POST(self):
        path = self._route()
        parts = path.split('/')
        data = _read_json_body(self)

        if path == '/api/backup':
            dest, count = markup_core.backup_store(
                store_dir(), os.path.join(store_dir(), '..', 'markup-backups'))
            return _json_response(self, 200, {'backup': dest, 'count': count})

        if len(parts) == 5 and parts[1] == 'api' and parts[2] == 'samples' and parts[4] == 'marks':
            sid = parts[3]
            found_sid, fname, path_ = self._find_sample(sid)
            if not found_sid:
                return _json_response(self, 404, {'error': 'unknown sample'})
            label = (str(data.get('label') or '')).upper()
            category = (str(data.get('category') or '')).upper()
            part_id = str(data.get('part') or 'document')
            block_id = data.get('block_id')
            try:
                start = int(data['start']); end = int(data['end'])
            except Exception:
                return _json_response(self, 400, {'error': 'start/end required'})
            if label not in ('TRUTH', 'FP', 'FN', 'NEW'):
                return _json_response(self, 400, {'error': 'label must be TRUTH/FP/FN/NEW'})
            if category not in markup_core.CATEGORIES:
                return _json_response(self, 400, {'error': 'bad category'})
            if start < 0 or end <= start:
                return _json_response(self, 400, {'error': 'invalid start/end range'})
            try:
                target = None
                for p in markup_core.extract_parts(path_):
                    if p['id'] == part_id:
                        for b in p['blocks']:
                            if b['id'] == block_id:
                                target = b
                                break
                        break
                if target is None:
                    return _json_response(self, 404, {'error': 'block not found'})
                if end > len(target['text']):
                    return _json_response(self, 400, {'error': 'range out of bounds'})
                while start < end and target['text'][start].isspace():
                    start += 1
                while end > start and target['text'][end - 1].isspace():
                    end -= 1
                if end <= start:
                    return _json_response(self, 400, {'error': 'selection contains only whitespace'})
                text = target['text'][start:end]
            except Exception:
                return _json_response(self, 500, {'error': 'extraction failed'})
            store = markup_core.load_marks(store_dir(), sid)
            counter = len(store['marks']) + 1
            mark = {
                'id': markup_core.make_mark_id(sid, counter),
                'sample_id': sid,
                'part': part_id,
                'block_id': block_id,
                'start': start,
                'end': end,
                'text': text,
                'category': category,
                'label': label if label in ('TRUTH', 'FP', 'FN') else 'NEW',
                'source': data.get('source') if data.get('source') in ('auto', 'manual') else 'manual',
                'created_at': time.time(),
                'updated_at': time.time(),
            }
            store['marks'].append(mark)
            markup_core.save_marks(store_dir(), sid, store)
            return _json_response(self, 201, mark)
        return _json_response(self, 404, {'error': 'not found'})

    def do_PATCH(self):
        path = self._route()
        parts = path.split('/')
        data = _read_json_body(self)
        if len(parts) == 6 and parts[1] == 'api' and parts[2] == 'samples' and parts[4] == 'marks':
            sid = parts[3]
            mid = parts[5]
            store = markup_core.load_marks(store_dir(), sid)
            target = None
            for m in store['marks']:
                if m.get('id') == mid:
                    target = m
                    break
            if target is None:
                return _json_response(self, 404, {'error': 'mark not found'})
            if 'label' in data:
                label = str(data.get('label') or '').upper()
                if label not in ('TRUTH', 'FP', 'FN', 'NEW'):
                    return _json_response(self, 400, {'error': 'bad label'})
                target['label'] = label
            if 'category' in data:
                cat = str(data.get('category') or '').upper()
                if cat not in markup_core.CATEGORIES:
                    return _json_response(self, 400, {'error': 'bad category'})
                target['category'] = cat
            target['updated_at'] = time.time()
            markup_core.save_marks(store_dir(), sid, store)
            return _json_response(self, 200, target)
        return _json_response(self, 404, {'error': 'not found'})

    def do_DELETE(self):
        path = self._route()
        parts = path.split('/')
        if len(parts) == 6 and parts[1] == 'api' and parts[2] == 'samples' and parts[4] == 'marks':
            sid = parts[3]
            mid = parts[5]
            store = markup_core.load_marks(store_dir(), sid)
            before = len(store['marks'])
            store['marks'] = [m for m in store['marks'] if m.get('id') != mid]
            if len(store['marks']) == before:
                return _json_response(self, 404, {'error': 'mark not found'})
            markup_core.save_marks(store_dir(), sid, store)
            return _json_response(self, 204, {})
        return _json_response(self, 404, {'error': 'not found'})


def main():
    ap = argparse.ArgumentParser(description='Local Inkognito Golden Set markup tool')
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--samples', default=None)
    ap.add_argument('--store', default=None)
    args = ap.parse_args()
    if args.samples:
        os.environ['INKOGNITO_MARKUP_SAMPLES'] = os.path.abspath(args.samples)
    if args.store:
        os.environ['INKOGNITO_MARKUP_STORE'] = os.path.abspath(args.store)
    host = '127.0.0.1'
    server = ThreadingHTTPServer((host, args.port), Handler)
    print(f'Markup tool listening on http://{host}:{args.port} (local only)')
    print(f'Samples: {samples_dir()}')
    print(f'Store:   {store_dir()}')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
