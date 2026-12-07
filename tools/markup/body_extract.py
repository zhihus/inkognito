# -*- coding: utf-8 -*-
"""Body extraction for the markup tool (document order, sdt-aware, nested tables)."""
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


def _localname(tag):
    return tag.split('}')[-1] if isinstance(tag, str) else ''


def _w_text(node):
    return ''.join(t.text or '' for t in node.iter('{%s}t' % W) if t.text)


def _hidden_in(node):
    return any(True for _ in node.iter('{%s}vanish' % W))


def _block_from_element(el, kind):
    text = _w_text(el)
    if not text.strip():
        return None
    return {'text': text, 'kind': kind, 'hidden': _hidden_in(el)}


def _direct_rows(tbl):
    rows = []
    for row in tbl.iter('{%s}tr' % W):
        parent = row.getparent()
        p_ln = _localname(parent.tag) if parent is not None else ''
        if p_ln in ('tbody', 'tbl'):
            rows.append(row)
    return rows


def _cell_text(tc):
    """Text of a single direct cell, excluding nested tables (emitted as their own blocks)."""
    parts = []

    def rec(el):
        for ch in el:
            ln = _localname(ch.tag)
            if ln == 'tbl':
                return
            if ln == 't':
                txt = ch.text or ''
                if txt:
                    parts.append(txt)
            else:
                rec(ch)

    rec(tc)
    return ''.join(parts)


def _row_text(row):
    """Text of a direct row, cells joined by ';' (nested tables excluded — they are emitted as their own blocks)."""
    cells = []
    for tc in row:
        if _localname(tc.tag) != 'tc':
            continue
        txt = _cell_text(tc)
        if txt:
            cells.append(txt)
    return ';'.join(cells)


def _row_block(row):
    text = _row_text(row)
    if not text.strip():
        return None
    return {'text': text, 'kind': 'table-row', 'hidden': _hidden_in(row)}


def _walk(el, out):
    for ch in el:
        ln = _localname(ch.tag)
        if ln == 'p':
            out.append(('paragraph', ch))
        elif ln == 'tbl':
            for row in _direct_rows(ch):
                out.append(('table-row', row))
            for nested in ch.iter('{%s}tbl' % W):
                if nested is not ch:
                    _walk(nested, out)
        elif ln in ('sdt', 'sdtContent'):
            _walk(ch, out)
        # sectPr / bookmark / proofErr / etc: skip


def extract_document_blocks(tree):
    body = tree.find('./{%s}body' % W)
    if body is None:
        return []
    items = []
    _walk(body, items)
    blocks = []
    for kind, el in items:
        if kind == 'table-row':
            b = _row_block(el)
        else:
            b = _block_from_element(el, kind)
        if b:
            b['id'] = f'doc-{len(blocks)}'
            b['part'] = 'document'
            blocks.append(b)
    return blocks
