"""Fedlex PDF of SR 101 (German) -> {file name: (title, [blocks])}.
    python -X utf8 pdfart.py <pdf> [art-file]    (prints one article for inspection)
"""
import re
import sys
from pypdf import PdfReader

HEAD = re.compile(r'^(\d+\. (Titel|Kapitel|Abschnitt)\b|Bundesverfassung der Schweizerischen|Inhaltsverzeichnis|Sachregister)')


def chunks(pdf):
    """Per page: runs of characters with one size and style on one text line: (y, x, size, bold, text, italic)."""
    import ctypes
    import pypdfium2 as pdfium
    import pypdfium2.raw as R
    doc = pdfium.PdfDocument(pdf)
    buf = ctypes.create_string_buffer(256)
    flags = ctypes.c_int()
    l, r, b, t = (ctypes.c_double() for _ in range(4))
    mtx = R.FS_MATRIX()
    for pno in range(len(doc)):
        tp = doc[pno].get_textpage()
        n = R.FPDFText_CountChars(tp.raw)
        lines_, cur, last = [], [], (0, 0)
        for i in range(n):
            u = chr(R.FPDFText_GetUnicode(tp.raw, i))
            if u in '\r\n':
                if cur:
                    lines_.append(cur)
                cur = []
                continue
            R.FPDFText_GetMatrix(tp.raw, i, ctypes.byref(mtx))
            sz = R.FPDFText_GetFontSize(tp.raw, i) * (abs(mtx.d) or 1)
            if u == '\x02' or R.FPDFText_IsGenerated(tp.raw, i) == 1:
                sz = 0
            R.FPDFText_GetFontInfo(tp.raw, i, buf, 256, ctypes.byref(flags))
            fn = buf.value.decode('latin-1')
            R.FPDFText_GetCharBox(tp.raw, i, ctypes.byref(l), ctypes.byref(r), ctypes.byref(b), ctypes.byref(t))
            if sz > 1.5 and cur and abs(b.value - last[1]) > 6 and l.value < last[0] - 50:
                lines_.append(cur)
                cur = []
            if sz > 1.5:
                last = (l.value, b.value)
            if sz > 1.5 and cur and cur[-1][1] > 1.5 and u != ' ' and cur[-1][0] != ' ' and 2.0 < l.value - cur[-1][6] < 40:
                cur.append((' ', 0, False, False, 0, 0, 0))
            cur.append((u, round(sz, 1), 'Bold' in fn, 'Italic' in fn, l.value, b.value, r.value))
        if cur:
            lines_.append(cur)
        out = []
        for ln_ in lines_:
            body = [c for c in ln_ if c[1] > 1.5]
            if not body:
                continue
            ys = sorted(c[5] for c in body if c[1] >= max(x[1] for x in body) - 0.1)
            y = ys[len(ys) // 2]
            run = None
            for c in ln_:
                if c[1] <= 1.5 and run:          # generated space
                    run[4] += c[0]
                    continue
                if run and (run[2], run[3], run[5]) == (c[1], c[2], c[3]):
                    run[4] += c[0]
                    continue
                if run:
                    out.append(tuple(run))
                run = [y, c[4], c[1], c[2], c[0], c[3]]
            if run:
                out.append(tuple(run))
        yield pno, out


def lines(pdf):
    """Yields (page, y, [(x, size, bold, text)]) for body lines, top to bottom."""
    for pno, cs in chunks(pdf):
        cs = [c for c in cs if 45 < c[0] < 545]
        left = min([c[1] for c in cs if c[2] > 8.5] or [0])
        rows = []
        for c in sorted(cs, key=lambda c: -c[0]):
            for row in rows:
                if abs(row[0] - c[0]) <= 3.5:
                    row[1].append(c)
                    break
            else:
                rows.append((c[0], [c]))
        for y, row in rows:
            row.sort(key=lambda c: c[1])
            body = [c for c in row if c[2] > 8.5]
            if not body:
                continue
            y = max(c[0] for c in body)
            keep = []
            for i, c in enumerate(row):
                if c[2] > 8.5:
                    keep.append(c)
                elif c[2] < 7.5 and i == 0 and re.fullmatch(r'\s*\d+[a-z]*\s*', c[4]):
                    keep.append((c[0], c[1], c[2], c[3], c[4].strip() + ' ', c[5]))
                elif c[2] < 7.5 and re.fullmatch(r'\s*(bis|ter|quater|quinquies|sexies|septies|octies|novies|decies)\s*', c[4]):
                    keep.append((c[0], c[1], 9.0, c[3], c[4].strip(), c[5]))
            yield pno, y, [(c[1] - left, c[2], c[3], c[4], c[5]) for c in keep]


def parse(pdf):
    arts = {}
    cur = None
    prev_y = prev_p = None
    for pno, y, row in lines(pdf):
        t = ''.join(c[3] for c in row)
        t = re.sub(r'\s+', ' ', t).strip()
        first_bold = row[0][2]
        gap = (prev_y - y) if prev_p == pno and prev_y is not None else 99
        prev_y, prev_p = y, pno
        m = re.match(r'^Art\. ?(\d+)([a-z]?)\s*(.*)$', t)
        if m and first_bold:
            name = f'art-{int(m.group(1)):03d}{m.group(2)}.md'
            tail = m.group(3).strip()
            if tail.startswith('(neu)'):     # adopted, not yet in force: the in-force text is the '(alt)' one
                cur = None
                continue
            if tail.startswith('(alt)'):
                tail = tail[5:].strip()
                arts.pop(name, None)
            t = f'Art. {int(m.group(1))}{m.group(2)} {tail}'
            m = re.match(r'^Art\. ?(\d+)([a-z]?)\s*(.*)$', t)
            cur = arts.setdefault(name, [f'Art. {int(m.group(1))}{m.group(2)}', m.group(3).strip(), []])
            hx = row[-1][0] if len(row) > 1 else 99
            continue
        if cur is None:
            continue
        if first_bold and HEAD.match(t):
            cur = None
            continue
        if not cur[2] and gap <= 11.2 and abs(row[0][0] - hx) < 3:
            cur[1] = (cur[1] + ' ' + t).strip()
            continue
        blocks = cur[2]
        numstart = bool(re.match(r'^\d+[a-z]* ', t) and row[0][1] < 7.5)
        if gap == 99 and blocks:   # first line of a page
            newblock = numstart or bool(ITEM.match(t)) or row[0][4] or blocks[-1][3].rstrip()[-1:] in '.:;!?…'
        else:
            newblock = not blocks or gap > 11.2 or numstart
        if not newblock:
            b = blocks[-1]
            if b[3].rstrip().endswith('\x02'):
                b[3] = b[3].rstrip() + t
            elif b[3].rstrip().endswith('-') and re.match(r'(und|oder|bis|sowie|als auch)\b', t):
                b[3] = b[3].rstrip() + ' ' + t
            elif b[3].rstrip().endswith('-') and t[:1].islower():
                b[3] = b[3].rstrip()[:-1].rstrip() + '\u00ad' + t   # soft join, resolved later
            else:
                b[3] = b[3] + ' ' + t
        else:
            blocks.append([row[0][0], row[0][4], row[0][1], t])
    return arts


ITEM = re.compile(r'^([a-z](?:bis|ter|quater|quinquies)?\.|\d+\.|–) ')
DICT = set()


def load_dict(*dirs):
    from pathlib import Path
    for d in dirs:
        for f in Path(d).glob('*.md'):
            DICT.update(re.findall(r'[\w‑-]+', f.read_text(encoding='utf-8').replace('\u2011', '-')))


def dehyph(t):
    def fix(m):
        a, b = m.group(1), m.group(2)
        if re.match(r'(und|oder|bis|sowie)$', b):
            return a + '- ' + b
        if (a + b) not in DICT and (a + '-' + b) in DICT:
            return a + '-' + b
        return a + b
    return re.sub(r'([\w]+)\x02\s*(\w+)', fix, t)


def render(art):
    title, head, blocks = art
    out, base, ix = [], 0, None
    for x, ital, size, t in blocks:
        t = re.sub(r'\s+', ' ', re.sub(r'\x02\s*', '', dehyph(t)).replace('\u00ad', '')).strip()
        if ital:
            out.append('## ' + t)
            base = 1
            continue
        if size < 7.5:
            out.append(('  - ' if base else '') + t)
            continue
        t = re.sub(r'^([a-z](?:bis|ter|quater|quinquies)?\.|\d+\.)(?=[A-Za-zÄÖÜäöü…])', r'\1 ', t)
        if ITEM.match(t):
            if ix is None or x < ix - 3:
                ix = x
            d = base + (1 if x < ix + 5 else 2)
            out.append('  ' * d + '- ' + t)
            continue
        out.append(('  - ' if base else '') + t)
    return '# ' + (title + ' ' + head.rstrip('*').rstrip()).strip() + '\n\n' + '\n\n'.join(out) + '\n'


if __name__ == '__main__':
    a = parse(sys.argv[1])
    print(len(a), 'articles')
    if len(sys.argv) > 2:
        t, h, b = a[sys.argv[2]]
        print(t, '|', h)
        for x in b:
            print(' *', round(x[0]), x[1], x[2], x[3][:140])
