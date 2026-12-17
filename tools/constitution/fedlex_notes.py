"""Write 101/notes.json "notes": the footnotes of Fedlex's German consolidation of the Federal Constitution (SR 101),
verbatim, each tied to the article (or the preamble / title) where Fedlex prints it; and add one line to 101/README.md.
Standard library only.

    python -X utf8 tools/constitution/fedlex_notes.py SRC_DIR
"""
import json, re, sys, urllib.request, html
from pathlib import Path
URL = ('https://fedlex.data.admin.ch/filestore/fedlex.data.admin.ch/eli/cc/1999/404/20240303/de/xml/'
       'fedlex-data-admin-ch-eli-cc-1999-404-20240303-de-xml-10.xml')
D = Path(__file__).resolve().parents[2] / 'landesrecht' / '1' / '101'
src = Path(sys.argv[1]); src.mkdir(parents=True, exist_ok=True)
f = src / 'bv-20240303-de.xml'
if not f.exists():
    f.write_bytes(urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'}), timeout=300).read())
s = f.read_text('utf-8')
arts = [(m.start(), m.group(1)) for m in re.finditer(r'<article eId="([^"]+)"', s)]
body = s.find('<body')
notes = []
for m in re.finditer(r'<authorialNote[^>]*>(.*?)</authorialNote>', s, re.S):
    t = html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'\s+', ' ', m.group(1)))).strip()
    prev = [a for a in arts if a[0] < m.start()]
    if m.start() < body:
        where = 'Titel'
    elif not prev:
        where = 'Präambel'
    else:
        e = prev[-1][1]
        end = s.find('</article>', prev[-1][0])
        where = ('Art. ' + e.split('_', 1)[1].replace('_', '')) if m.start() < end else 'nach Art. ' + e.split('_', 1)[1].replace('_', '')
    notes.append({'provision': where, 'note': t, 'source': 'https://fedlex.data.admin.ch/eli/cc/1999/404/20240303/de'})
p = D / 'notes.json'
d = json.loads(p.read_text('utf-8')) if p.exists() else {'status': [], 'notes': []}
d['notes'] = notes
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', 'utf-8', newline='\n')
LINE = '- `notes.json`: die Fussnoten der Fedlex-Fassung vom 3. März 2024 (Volksabstimmung, AS- und BBl-Fundstellen), wörtlich, nach Artikel.'
r = D / 'README.md'; t = r.read_text('utf-8')
if LINE not in t:
    r.write_text(t.rstrip('\n') + '\n\n' + LINE + '\n', 'utf-8', newline='\n')
print(len(notes), 'footnotes;', len(re.findall(r'<authorialNote', s)), 'in the XML')
