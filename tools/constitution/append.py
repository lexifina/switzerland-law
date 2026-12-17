"""Appends the currency and cash amendment of the Federal Constitution (SR 101, Art. 99) to the switzerland-law
repository (append-only: one new commit on main).

    python -X utf8 append.py --repo DIR [--src DIR] [--offline] [--dry-run]

The Federal Assembly's decree of 17 September 2025 on the Swiss currency and the supply of cash (BBl 2025 2885), the
direct counter-proposal to the popular initiative "Bargeld ist Freiheit", adds Art. 99 para. 1bis and 2bis. People
and cantons accepted it on 8 March 2026; the Federal Council validated the result on 7 December 2026
(BBl 2026 3252). Under Art. 195 of the Constitution an amendment is in force once people and cantons accept it, so
the commit is dated 2026-03-08. The amendment is not yet in the Official Compilation (AS) or in Fedlex's
consolidated SR 101, so its wording is read from the decree itself.

The script reads the decree and the result (saved to --src, default: a src/ folder beside the repository), checks
that 101/art-099.md still holds the four paragraphs of the 2024 consolidation and that the result names the
counter-proposal as accepted, inserts the two new paragraphs in order and commits with the In-force trailer.

The commit is dated noon Europe/Zurich on the in-force day; the committer is Lexifina, dated now.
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
from pathlib import Path

FS = 'https://fedlex.data.admin.ch/filestore/fedlex.data.admin.ch/eli/'
DECREE = ('https://fedlex.data.admin.ch/eli/fga/2025/2885', FS + 'fga/2025/2885/de/html/fedlex-data-admin-ch-eli-fga-2025-2885-de-html.html')
RESULT = ('https://fedlex.data.admin.ch/eli/fga/2026/3252', FS + 'fga/2026/3252/de/html/fedlex-data-admin-ch-eli-fga-2026-3252-de-html.html')
AUTHOR = ('BBl 2025 2885', 'bbl-2025-2885@fedlex.invalid')
DAY = '2026-03-08'


def fetch(url: str, path: Path, offline: bool) -> bytes:
    if not path.exists():
        if offline:
            sys.exit(f'missing {path} (--offline)')
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    return path.read_bytes()


def text(raw: bytes) -> str:
    s = raw.decode('utf-8')
    s = re.sub(r'<sup>\s*<a[^>]*>.*?</a>\s*</sup>', '', s, flags=re.S)  # footnote references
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
    repo = a.repo.resolve()
    src = (a.src or repo.parent / 'src').resolve()
    raw_d = fetch(DECREE[1], src / 'bbl-2025-2885-de.html', a.offline)
    raw_r = fetch(RESULT[1], src / 'bbl-2026-3252-de.html', a.offline)
    sha_d, sha_r = hashlib.sha256(raw_d).hexdigest(), hashlib.sha256(raw_r).hexdigest()
    d, r = text(raw_d), re.sub(r'\s+', ' ', text(raw_r))

    # The two new paragraphs, as the decree states them.
    new = dict(re.findall(r'\b(1bis|2bis) (Die [^\n]+?\.)$', d, re.M))
    assert new == {'1bis': 'Die schweizerische Währung ist der Franken.',
                   '2bis': 'Die Schweizerische Nationalbank gewährleistet die Bargeldversorgung.'}, new
    assert re.search(r'Gegenentwurf ?: Der Gegenentwurf ist vom Volk mit [\d ]+ Ja gegen [\d ]+ Nein und von allen '
                     r'Ständen angenommen worden', r), 'result: counter-proposal not found as accepted'
    assert 'Volksabstimmung vom 8. März 2026' in r

    rel = 'landesrecht/1/101/art-099.md'
    old = (repo / rel).read_text(encoding='utf-8')
    paras = old.rstrip('\n').split('\n\n')
    assert paras[0] == '# Art. 99 Geld- und Währungspolitik' and [p.split(' ', 1)[0] for p in paras[1:]] == ['1', '2', '3', '4'], paras
    out = [paras[0], paras[1], '1bis ' + new['1bis'], paras[2], '2bis ' + new['2bis'], paras[3], paras[4]]
    (repo / rel).write_text('\n\n'.join(out) + '\n', encoding='utf-8', newline='\n')

    readme = (repo / 'landesrecht/1/101/README.md').read_text(encoding='utf-8')
    row = '| [Art. 99](art-099.md) | Geld- und Währungspolitik | 0 |  |'
    assert row in readme
    readme = readme.replace(row, f'| [Art. 99](art-099.md) | Geld- und Währungspolitik | 1 | {DAY} |')
    readme = readme.rstrip('\n') + (f'\n\nArt. 99 Abs. 1bis und 2bis: text from the decree of 17 September 2025 (<{DECREE[0]}>, sha256 {sha_d}); '
                                    f'result of the vote of 8 March 2026 (<{RESULT[0]}>, sha256 {sha_r}); retrieved {dt.date.today().isoformat()}.\n')
    (repo / 'landesrecht/1/101/README.md').write_text(readme, encoding='utf-8', newline='\n')

    msg = f'''BV: Art. 99 (BBl 2025 2885)

Bundesbeschluss über die schweizerische Währung und die Bargeldversorgung (direkter Gegenentwurf zur
Volksinitiative «Ja zu einer unabhängigen, freien Schweizer Währung mit Münzen oder Banknoten
(Bargeld ist Freiheit)»)

Geändert: Art. 99 (Abs. 1bis und 2bis eingefügt)

Not yet in the Official Compilation (AS) or Fedlex's consolidated SR 101: the wording is the decree's
(BBl 2025 2885, sha256 {sha_d}). The Federal Council validated the result on 7 December 2026
(BBl 2026 3252, sha256 {sha_r}).

Type: Direct counter-proposal accepted by the people and the cantons
Adopted: 2025-09-17
Vote: {DAY}
In-force: {DAY}
Affecting: SR 101 Art. 99
Source: {DECREE[0]}
Result: {RESULT[0]}
Kind: constitution
'''
    paths = [rel, 'landesrecht/1/101/README.md', 'tools/constitution/append.py']
    me, tool = Path(__file__).resolve(), repo / 'tools/constitution/append.py'
    if me != tool:
        tool.parent.mkdir(parents=True, exist_ok=True)
        tool.write_bytes(me.read_bytes())
    if a.dry_run:
        print(msg)
        return
    subprocess.run(['git', 'add', '--', *paths], cwd=repo, check=True)
    env = {**os.environ, 'GIT_AUTHOR_NAME': AUTHOR[0], 'GIT_AUTHOR_EMAIL': AUTHOR[1],
           'GIT_AUTHOR_DATE': f'{DAY}T12:00:00+0100', 'GIT_COMMITTER_NAME': 'Lexifina',
           'GIT_COMMITTER_EMAIL': 'switzerland-law@lexifina.com',
           'GIT_COMMITTER_DATE': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+0000')}
    subprocess.run(['git', '-c', 'user.name=Lexifina', '-c', 'user.email=switzerland-law@lexifina.com', 'commit', '-q',
                    '-F', '-'], cwd=repo, input=msg, text=True, encoding='utf-8', env=env, check=True)


if __name__ == '__main__':
    main()
