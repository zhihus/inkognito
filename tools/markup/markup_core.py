# -*- coding: utf-8 -*-
"""Core logic for the Inkognito markup tool.

Pure-stdlib extraction/detection/storage helpers. No confidential values are
printed to logs. Output paths are passed in by the caller.
"""
import json, os, re, hashlib, time
import zipfile
from body_extract import extract_document_blocks
from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
O = 'urn:schemas-microsoft-com:office:office'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'

CATEGORIES = ('PERSON', 'PHONE', 'EMAIL', 'ADDRESS', 'COMMERCIAL_SECRET', 'OTHER')
LABELS = ('NEW', 'TRUTH', 'FP')  # NEW = auto-detected, unreviewed

CORE_METADATA_LABELS = {
    'title': 'Название документа',
    'subject': 'Тема',
    'creator': 'Автор',
    'keywords': 'Ключевые слова',
    'description': 'Описание',
    'lastModifiedBy': 'Последний редактор',
    'revision': 'Редакция',
    'created': 'Дата создания',
    'modified': 'Дата изменения',
    'category': 'Категория',
    'contentStatus': 'Статус содержимого',
    'identifier': 'Идентификатор',
    'language': 'Язык',
    'version': 'Версия',
}
APP_METADATA_LABELS = {
    'Template': 'Шаблон документа',
    'Application': 'Создавшее приложение',
    'Company': 'Организация из свойств документа',
    'Manager': 'Ответственное лицо из свойств документа',
    'HyperlinkBase': 'Базовый адрес ссылок',
    'TitlesOfParts': 'Названия частей документа',
}

SAMPLE_ID_ORDER = [f'SAMPLE-{i:02d}' for i in range(1, 10)]

EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+', re.UNICODE)
PHONE_RE = re.compile(
    r'(?:\+?7|8)[\s\-().]{0,6}\d{3}[\s\-().]{0,6}\d{3}[\s\-().]{0,6}\d{2}[\s\-().]{0,6}\d{2}',
    re.UNICODE)


def sample_files(samples_dir):
    """Return list of (sample_id, filename, abs_path) sorted alphabetically."""
    docx = sorted(f for f in os.listdir(samples_dir) if f.lower().endswith('.docx'))
    out = []
    for i, f in enumerate(docx):
        if i >= len(SAMPLE_ID_ORDER):
            break
        out.append((SAMPLE_ID_ORDER[i], f, os.path.join(samples_dir, f)))
    return out


def _w_text(node):
    parts = []
    for t in node.iter('{%s}t' % W):
        if t.text:
            parts.append(t.text)
    return ''.join(parts)


def _hidden_in(node):
    for vanish in node.iter('{%s}vanish' % W):
        return True
    return False


def _block_from_element(el, part_id, kind, seq):
    """Create a block dict from a paragraph-like element."""
    text = _w_text(el)
    if not text.strip() and kind != 'comment':
        return None
    return {
        'id': f'{part_id}-{seq}',
        'part': part_id,
        'kind': kind,
        'text': text,
        'hidden': _hidden_in(el),
    }


def _metadata_part(z, names):
    """Extract reviewable textual properties without inspecting document media."""
    blocks = []

    def add(label, value):
        value = (value or '').strip()
        if not value:
            return
        blocks.append({
            'id': f'metadata-{len(blocks)}',
            'part': 'metadata',
            'kind': 'metadata',
            'label': label,
            'text': value,
            'hidden': False,
        })

    if 'docProps/core.xml' in names:
        root = etree.fromstring(z.read('docProps/core.xml'))
        for node in root:
            key = etree.QName(node).localname
            label = CORE_METADATA_LABELS.get(key)
            if label:
                add(f'Основные свойства · {label}', ''.join(node.itertext()))

    if 'docProps/app.xml' in names:
        root = etree.fromstring(z.read('docProps/app.xml'))
        for node in root:
            key = etree.QName(node).localname
            label = APP_METADATA_LABELS.get(key)
            if label:
                values = [value.strip() for value in node.itertext() if value and value.strip()]
                add(f'Свойства приложения · {label}', '; '.join(values))

    if 'docProps/custom.xml' in names:
        root = etree.fromstring(z.read('docProps/custom.xml'))
        for node in root:
            if etree.QName(node).localname != 'property':
                continue
            name = (node.get('name') or '').strip() or 'Без имени'
            values = [value.strip() for value in node.itertext() if value and value.strip()]
            add(f'Пользовательское свойство · {name}', '; '.join(values))

    if not blocks:
        return None
    return {'id': 'metadata', 'kind': 'metadata', 'title': 'Метаданные файла',
            'blocks': blocks}


def extract_parts(path, max_parts=None):
    """Extract text blocks from a DOCX, in document order.

    Returns a list of parts: {id, kind, blocks:[{id, part, kind, text, hidden}]}.
    The document part keeps a single flat list of blocks (paragraph + table-row).
    """
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        parts = []

        # document body
        if 'word/document.xml' in names:
            tree = etree.fromstring(z.read('word/document.xml'))
            blocks = extract_document_blocks(tree)
            if blocks:
                parts.append({'id': 'document', 'kind': 'paragraph', 'blocks': blocks})

        # footnotes / endnotes
        for part_name, kind in (('word/footnotes.xml', 'footnote'),
                                ('word/endnotes.xml', 'endnote')):
            if part_name in names:
                tree = etree.fromstring(z.read(part_name))
                blocks = []
                seq = 0
                tag_name = 'footnote' if kind == 'footnote' else 'endnote'
                for fn in tree.iter('{%s}%s' % (W, tag_name)):
                    ftype = fn.get('{%s}type' % W)
                    if ftype in ('separator', 'continuationSeparator', None):
                        # skip internal separator notes
                        if ftype is None:
                            # real footnote without type attribute: include
                            pass
                        else:
                            continue
                    text = _w_text(fn)
                    if not text.strip():
                        continue
                    blocks.append({'id': f'{kind}-{seq}', 'part': kind, 'kind': kind,
                                   'text': text, 'hidden': False})
                    seq += 1
                if blocks:
                    parts.append({'id': kind, 'kind': kind, 'blocks': blocks})

        # headers / footers
        hdr_footer_xml = sorted([n for n in names
                                if re.match(r'word/(header|footer)\d+\.xml$', n)],
                               )
        for idx, hf in enumerate(hdr_footer_xml):
            is_footer = '/footer' in hf
            kind = 'footer' if is_footer else 'header'
            tree = etree.fromstring(z.read(hf))
            blocks = []
            seq = 0
            for el in tree.iter('{%s}p' % W):
                b = _block_from_element(el, kind, kind, seq)
                if b:
                    b['id'] = f'{kind}-{seq}'
                    b['part'] = kind
                    blocks.append(b)
                    seq += 1
            if blocks:
                parts.append({'id': kind, 'kind': kind, 'blocks': blocks})

        # comments
        if 'word/comments.xml' in names:
            tree = etree.fromstring(z.read('word/comments.xml'))
            blocks = []
            seq = 0
            for c in tree.iter('{%s}comment' % W):
                text = _w_text(c)
                if not text.strip():
                    continue
                # author is intentionally hidden from the UI
                blocks.append({'id': f'comment-{seq}', 'part': 'comment',
                               'kind': 'comment', 'text': text, 'hidden': False,
                               'author_hidden': True})
                seq += 1
            if blocks:
                parts.append({'id': 'comment', 'kind': 'comment', 'blocks': blocks})

        metadata = _metadata_part(z, names)
        if metadata:
            # Keep metadata at the top so it is easy to review and annotate.
            parts.insert(0, metadata)

    return parts


def part_text_with_offsets(part):
    """Return (full_text, block_ranges) where block_ranges is list of
    (block_id, start_in_full, end_in_full)."""
    full = []
    ranges = []
    pos = 0
    for blk in part['blocks']:
        # separators: single newline between blocks so spans don't cross blocks
        sep = ' ' if full else ''
        full.append(sep + blk['text'])
        ranges.append((blk['id'], pos + len(sep), pos + len(sep) + len(blk['text'])))
        pos += len(sep) + len(blk['text'])
    return ''.join(full), ranges


def detect_email_phone(text):
    spans = []
    for m in EMAIL_RE.finditer(text):
        spans.append({'start': m.start(), 'end': m.end(), 'category': 'EMAIL',
                      'source': 'auto', 'label': 'NEW'})
    for m in PHONE_RE.finditer(text):
        spans.append({'start': m.start(), 'end': m.end(), 'category': 'PHONE',
                      'source': 'auto', 'label': 'NEW'})
    return spans


_NATASHA_CACHE = None
def _natasha():
    global _NATASHA_CACHE
    if _NATASHA_CACHE is None:
        from natasha import Doc, Segmenter, NewsEmbedding, NewsMorphTagger, NewsNERTagger, NamesExtractor, MorphVocab
        segmenter = Segmenter()
        emb = NewsEmbedding()
        morph = NewsMorphTagger(emb=emb)
        ner = NewsNERTagger(emb=emb)
        extractor = NamesExtractor(MorphVocab())
        _NATASHA_CACHE = (segmenter, morph, ner, extractor)
    return _NATASHA_CACHE


def detect_persons(text):
    try:
        segmenter, morph, ner, extractor = _natasha()
        from natasha import Doc
        doc = Doc(text)
        doc.segment(segmenter)
        doc.tag_morph(morph)
        doc.tag_ner(ner)
        spans = extractor(text)
        out = []
        for span in spans:
            s = text[span.start:span.stop]
            if len(s.split()) < 2:
                continue
            out.append({'start': span.start, 'end': span.stop, 'category': 'PERSON',
                        'source': 'auto', 'label': 'NEW'})
        return out
    except Exception:
        return []


def detect_in_part(part, use_names=True):
    full, ranges = part_text_with_offsets(part)
    spans = detect_email_phone(full)
    if use_names:
        spans += detect_persons(full)
    out_spans = []
    for s in spans:
        for bid, bs, be in ranges:
            if s['end'] <= bs or s['start'] >= be:
                continue
            out_spans.append({**s, 'block_id': bid})
            break
    return full, out_spans


def marks_path(store_dir, sample_id):
    return os.path.join(store_dir, f'{sample_id}.json')


def load_marks(store_dir, sample_id):
    p = marks_path(store_dir, sample_id)
    if not os.path.exists(p):
        return {'sample_id': sample_id, 'marks': [], 'created_at': time.time(),
                'updated_at': time.time()}
    with open(p, 'r', encoding='utf-8') as f:
        data = json.load(f)
    data.setdefault('marks', [])
    return data


def save_marks(store_dir, sample_id, data):
    os.makedirs(store_dir, exist_ok=True)
    p = marks_path(store_dir, sample_id)
    tmp = p + '.tmp'
    data['updated_at'] = time.time()
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def make_mark_id(sample_id, counter):
    return f'm-{sample_id.lower().replace("-", "")}-{counter}-{int(time.time())}'


def backup_store(store_dir, backup_root):
    if not os.path.isdir(store_dir):
        os.makedirs(store_dir, exist_ok=True)
        return None, 0
    ts = time.strftime('%Y%m%d-%H%M%S')
    dest = os.path.join(backup_root, ts)
    os.makedirs(dest, exist_ok=False)
    count = 0
    for name in os.listdir(store_dir):
        if name.endswith('.json'):
            with open(os.path.join(store_dir, name), 'rb') as f:
                blob = f.read()
            with open(os.path.join(dest, name), 'wb') as f:
                f.write(blob)
            count += 1
    return dest, count


def progress_for(store_dir, sample_id):
    data = load_marks(store_dir, sample_id)
    marks = data.get('marks', [])
    reviewed = sum(1 for m in marks if m.get('label') in ('TRUTH', 'FP'))
    total = len(marks)
    pct = 0 if total == 0 else round(100 * reviewed / total)
    return {'sample_id': sample_id, 'total': total, 'reviewed': reviewed,
            'pct': pct}
