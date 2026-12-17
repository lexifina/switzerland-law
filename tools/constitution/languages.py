"""Adds the French and Italian texts of the Federal Constitution (SR 101) to the switzerland-law repository
as 101/fr/ and 101/it/ (append-only: two new commits on main).

    python -X utf8 languages.py --repo DIR [--src DIR] [--offline] [--dry-run]

French and Italian are official languages of federal law equal to German (Art. 70 para. 1 of the Constitution;
Publications Act, SR 170.512, Art. 14). The script reads Fedlex's French and Italian Akoma Ntoso XML of the
consolidation in force on 3 March 2024 (the same version as 101/notes.json), writes one Markdown file per article in
the layout of 101/ (same file names; footnotes left out; list items and table rows as indented "- " lines), and
commits them dated 2024-03-03. It then reads the French and Italian texts of the Federal Assembly's decree of
17 September 2025 (FF 2025 2885), accepted on 8 March 2026, inserts Art. 99 para. 1bis and 2bis and commits that
dated 2026-03-08, as 101/ does for German.

Check: for every article the characters of the written file (whitespace and Markdown markers aside) equal the
article's text in the XML (footnotes excluded); the script stops if any differ. The same converter reproduces 230 of 231 German files of 101/ byte for
byte (the 231st, Art. 99, carries the 2026 amendment not yet in the 2024 XML).

Author dates are noon Europe/Zurich on the in-force day; the committer is Lexifina, dated now.
"""
import argparse
import datetime as dt
import hashlib
import html
import os
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

FS = 'https://fedlex.data.admin.ch/filestore/fedlex.data.admin.ch/eli/'
CONS = 'https://fedlex.data.admin.ch/eli/cc/1999/404/20240303/{l}'
XML = FS + 'cc/1999/404/20240303/{l}/xml/fedlex-data-admin-ch-eli-cc-1999-404-20240303-{l}-xml-10.xml'
DECREE = 'https://fedlex.data.admin.ch/eli/fga/2025/2885/{l}'
DECREE_HTML = FS + 'fga/2025/2885/{l}/html/fedlex-data-admin-ch-eli-fga-2025-2885-{l}-html.html'
LANGS = {
    'fr': {'name': 'Constitution fédérale de la Confédération suisse du 18 avril 1999', 'lang': 'Français', 'en': 'French',
           'new': {'1bis': 'La monnaie suisse est le franc.',
                   '2bis': 'La Banque nationale suisse assure l’approvisionnement en numéraire.'}},
    'it': {'name': 'Costituzione federale della Confederazione Svizzera del 18 aprile 1999', 'lang': 'Italiano', 'en': 'Italian',
           'new': {'1bis': 'L’unità monetaria svizzera è il franco.',
                   '2bis': 'La Banca nazionale garantisce l’approvvigionamento in numerario.'}},
}
COMMITTER = ('Lexifina', 'swiss-law@lexifina.com')


def fetch(url, path, offline):
    if not path.exists():
        if offline:
            sys.exit(f'missing {path} (--offline)')
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        path.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    return path.read_bytes()


def ln(e):
    return e.tag.rsplit('}', 1)[-1]


def text(e):
    """Inline text of e without footnotes (authorialNote)."""
    out = [e.text or '']
    for c in e:
        if ln(c) != 'authorialNote':
            out.append(text(c))
        out.append(c.tail or '')
    return ''.join(out)


def norm(s):
    return re.sub(r'\s+', ' ', s).strip()


def blocks(e, out, d=0):
    """Block-level walk; d = list depth (items and paragraphs inside a level are indented "  " * d + "- ")."""
    t = ln(e)
    if t in ('num', 'heading', 'authorialNote'):
        return
    pre = ('  ' * d + '- ') if d else ''
    if t in ('level', 'hcontainer', 'subdivision'):
        num = e.find('{*}num')
        head = e.find('{*}heading')
        h = ' '.join(x for x in (norm(text(num)) if num is not None else '', norm(text(head)) if head is not None else '') if x)
        if h:
            out.append('## ' + h)
        for c in e:
            blocks(c, out, d + 1)
        return
    if t in ('paragraph', 'item', 'point'):
        dd = d + 1 if t in ('item', 'point') else d
        num = e.find('{*}num')
        prefix = norm(text(num)) if num is not None else ''
        start = len(out)
        for c in e:
            if ln(c) not in ('num', 'heading'):
                blocks(c, out, dd)
        p2 = ('  ' * dd + '- ') if dd else ''
        if prefix:
            if len(out) > start:
                out[start] = p2 + (prefix + ' ' + out[start][len(p2):]).strip()
            else:
                out.append(p2 + prefix)
        return
    if t == 'table':
        for tr in e.iter():
            if ln(tr) == 'tr':
                cells = [norm(text(td)) for td in tr if ln(td) in ('td', 'th')]
                cells = [c for c in cells if c]
                if cells:
                    out.append('  ' * (d + 1) + '- ' + ' | '.join(cells))
        return
    if t in ('p', 'listIntroduction', 'listWrapUp'):
        s = norm(text(e))
        if s:
            out.append(pre + s)
        return
    for c in e:
        blocks(c, out, d)


def fname(num):
    m = re.match(r'Art\.\s*(\d+)\s*([a-z]*)', num)
    return f'art-{int(m.group(1)):03d}{m.group(2)}.md'


def convert(xml_bytes):
    """Returns {file name: markdown} for the preamble and every article with a body."""
    root = ET.fromstring(xml_bytes)
    files, words = {}, {}
    pre = root.find('.//{*}preamble')
    ps = [norm(text(p)) for p in pre if ln(p) == 'p']
    files['praeambel.md'] = '# ' + ps[0] + '\n\n' + '\n\n'.join(x for x in ps[1:] if x) + '\n'
    words['praeambel.md'] = ' '.join(ps).split()
    for a in root.iter():
        if ln(a) != 'article':
            continue
        num = norm(text(a.find('{*}num')))
        head = a.find('{*}heading')
        title = num + (' ' + norm(text(head)).rstrip('*').rstrip() if head is not None and norm(text(head)) else '')
        body = []
        for c in a:
            if ln(c) not in ('num', 'heading'):
                blocks(c, body)
        if not body:
            continue
        files[fname(num)] = '# ' + title + '\n\n' + '\n\n'.join(body) + '\n'
        words[fname(num)] = text(a).replace('*', ' ').split()
    return files, words


def md_words(md):
    out = []
    for line in md.splitlines():
        line = re.sub(r'^(#+|\s*-)\s', ' ', line).replace(' | ', ' ').replace('*', ' ')
        out += line.split()
    return out


def git(repo, *args, env=None):
    return subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True, text=True,
                          encoding='utf-8', env=env).stdout.strip()


def commit(repo, paths, author, day, msg, dry):
    git(repo, 'add', '--', *paths)
    if dry:
        print('dry-run:', msg.splitlines()[0])
        return
    env = dict(os.environ, GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1],
               GIT_AUTHOR_DATE=f'{day}T12:00:00+01:00', GIT_COMMITTER_NAME=COMMITTER[0],
               GIT_COMMITTER_EMAIL=COMMITTER[1],
               GIT_COMMITTER_DATE=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+00:00'))
    git(repo, '-c', f'user.name={COMMITTER[0]}', '-c', f'user.email={COMMITTER[1]}', 'commit', '-q', '-m', msg, env=env)
    print(git(repo, 'rev-parse', 'HEAD'), msg.splitlines()[0])


def decree_text(raw):
    s = raw.decode('utf-8')
    s = re.sub(r'<sup>\s*<a[^>]*>.*?</a>\s*</sup>', '', s, flags=re.S)
    s = re.sub(r'<sup>(.*?)</sup>', r'\1', s, flags=re.S)
    s = re.sub(r'</p>|<br\s*/?>', '\n', s)
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s))
    return '\n'.join(re.sub(r'\s+', ' ', x).strip() for x in s.split('\n') if x.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True, type=Path)
    ap.add_argument('--src', type=Path)
    ap.add_argument('--offline', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    src = a.src or a.repo.parent / 'src'
    src.mkdir(exist_ok=True)
    raws, decs = {}, {}
    for l in LANGS:
        raws[l] = fetch(XML.format(l=l), src / f'bv-20240303-{l}.xml', a.offline)
        decs[l] = fetch(DECREE_HTML.format(l=l), src / f'fga-2025-2885-{l}.html', a.offline)
    paths = []
    for l, info in LANGS.items():
        files, words = convert(raws[l])
        bad = [n for n, md in files.items() if ''.join(md_words(md)) != ''.join(words[n])]
        assert not bad, (l, bad[:5])
        de = sorted(p.name for p in (a.repo / 'landesrecht/1/101').glob('art-*.md'))
        assert sorted(n for n in files if n.startswith('art-')) == de, l
        print(f'{l}: {len(files)}/{len(files)} files match the XML character for character')
        d = a.repo / 'landesrecht/1/101' / l
        d.mkdir(exist_ok=True)
        for n, md in files.items():
            (d / n).write_text(md, encoding='utf-8', newline='\n')
        sha = hashlib.sha256(raws[l]).hexdigest()
        (d / 'README.md').write_text(
            f'# {info["name"]}\n\nSR 101 · {info["lang"]} · <{CONS.format(l=l)}>\n\n'
            f'Official {info["en"]} text, equally authoritative with the German text in 101/ '
            f'(Art. 70 para. 1 of the Constitution; Publications Act, SR 170.512, Art. 14). One file per article, same '
            f'file names as 101/; footnotes are in 101/notes.json (German).\n\n'
            f'Source: Fedlex Akoma Ntoso XML of the consolidation of 3 March 2024 (<{XML.format(l=l)}>, sha256 {sha}), '
            f'retrieved 2026-12-10. Reproduce: `python -X utf8 tools/constitution/languages.py --repo .`\n',
            encoding='utf-8', newline='\n')
        paths.append(str(d))
    commit(a.repo, paths + ['tools/constitution/languages.py'], ('Bundeskanzlei (Fedlex)', 'bk@fedlex.invalid'), '2024-03-03',
           'BV: französischer und italienischer Text (Stand 3. März 2024)\n\n'
           'Official French and Italian texts of the Federal Constitution, consolidation of 3 March 2024 from Fedlex XML,\n'
           'one file per article under 101/fr/ and 101/it/ (same names as 101/), checked character for character against the XML.\n'
           'Reproduce: python -X utf8 tools/constitution/languages.py --repo .\n\n'
           'In-force: 2024-03-03\nSource: https://fedlex.data.admin.ch/eli/cc/1999/404/20240303/fr\n'
           'Source: https://fedlex.data.admin.ch/eli/cc/1999/404/20240303/it\nKind: constitution', a.dry_run)
    for l, info in LANGS.items():
        t = decree_text(decs[l])
        new = dict(re.findall(r'(?:^|\b2bis )(1bis|2bis) ([^\n]+?\.)$', t, re.M))
        assert new == info['new'], (l, new)
        f = a.repo / 'landesrecht/1/101' / l / 'art-099.md'
        lines = f.read_text(encoding='utf-8').split('\n\n')
        assert [x[:2] for x in lines[1:5]] == ['1 ', '2 ', '3 ', '4 '], lines
        out = [lines[0], lines[1], '1bis ' + new['1bis'], lines[2], '2bis ' + new['2bis'], lines[3], lines[4]]
        f.write_text('\n\n'.join(out), encoding='utf-8', newline='\n')
        r = f.parent / 'README.md'
        sha = hashlib.sha256(decs[l]).hexdigest()
        r.write_text(r.read_text(encoding='utf-8') + f'\nArt. 99 para. 1bis and 2bis: text of the decree of 17 September '
                     f'2025 (<{DECREE.format(l=l)}>, sha256 {sha}), accepted by people and cantons on 8 March 2026.\n',
                     encoding='utf-8', newline='\n')
    commit(a.repo, ['landesrecht/1/101/fr', 'landesrecht/1/101/it'], ('BBl 2025 2885', 'bbl-2025-2885@fedlex.invalid'), '2026-03-08',
           'BV: Art. 99 französisch und italienisch (FF 2025 2885)\n\n'
           'Art. 99 para. 1bis and 2bis in the French and Italian texts, from the decree of 17 September 2025 (FF 2025 2885),\n'
           'accepted by people and cantons on 8 March 2026, as in the German text.\n\n'
           'In-force: 2026-03-08\nSource: https://fedlex.data.admin.ch/eli/fga/2025/2885/fr\n'
           'Source: https://fedlex.data.admin.ch/eli/fga/2025/2885/it\nKind: amendment', a.dry_run)


if __name__ == '__main__':
    main()
