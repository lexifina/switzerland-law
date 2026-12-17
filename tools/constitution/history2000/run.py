"""Adds the dated versions of the Federal Constitution (SR 101) in force from 1 January 2000 to 2020 to the
switzerland-law repository (append-only: one commit per Fedlex version, oldest first, then one commit restoring the
current text).

    python -X utf8 tools/constitution/history2000/run.py --repo DIR --work DIR [--offline] [--dry-run]

Fedlex publishes the consolidations of SR 101 before 2021 only as PDF (and Word); its structured XML starts with the
version of 1 January 2021, which is the first version in 101/. The script:

1. lists the German consolidations of https://fedlex.data.admin.ch/eli/cc/1999/404 with their PDF manifestations
   (SPARQL endpoint) and downloads the 31 PDFs dated before 2021 into WORK/src/pdf/;
2. reads each PDF with pdfium (pdfart.py): text lines, font size and style per character run, so that footnote
   references, footnotes, running heads and page numbers are dropped, paragraph numbers kept, and articles split on
   their bold "Art. N" headings; renders the article in the layout of 101/ (paragraph numbers, indented list items,
   "##" sub-headings in Art. 196/197);
3. walks back from the 2021-01-01 text in 101/ (hist.py): an article whose characters (whitespace, hyphens and
   line-break hyphenation aside) equal those of the next later version keeps that version's text; an article that
   differs, or is new, takes the text rendered from the PDF; an article missing from the PDF (or printed only as
   "…", repealed) is absent. Articles printed twice as "(alt)" and "(neu)" (2003-2009: adopted, not yet in force)
   keep the "(alt)" text in force;
4. two Fedlex PDFs predate the inclusion of an amendment already in force (Art. 195: on acceptance by people and
   cantons): the 2010-03-07 PDF lacks the 2009-11-29 amendments to Art. 72 and 86, the 2011-01-01 PDF lacks the
   2010-11-28 amendments to Art. 121 and 197. Those articles keep the text of the earlier version. The 2003-08-01
   PDF prints Art. 139a (general popular initiative, adopted 9 Feb 2003) as in force, while every later PDF until its
   repeal (2009) prints it as not in force; the 2003-08-01 version follows the later ones;
5. commits each version (author: the Official Compilation (AS) reference of the amendment in force that day, from
   the Fedlex footnotes in 101/notes.json; dated noon Europe/Zurich), then one commit that restores 101/ exactly as
   it was before (the current text).

The checker that validates the approach: the same reader applied to the 2021-01-01 PDF gives, for 226 of 228
articles, the same characters as the XML-derived 101/ files (Art. 196/197 differ only in the sub-heading numbers the
XML omits).
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMMITTER = ('Lexifina', 'swiss-law@lexifina.com')
FIX = {'2010-03-07': ('2009-11-29', ['art-072.md', 'art-086.md']), '2011-01-01': ('2010-11-28', ['art-121.md', 'art-197.md']),
       '2003-08-01': ('2003-04-01', ['art-139a.md'])}
M = {'Jan.': 1, 'Febr.': 2, 'März': 3, 'April': 4, 'Mai': 5, 'Juni': 6, 'Juli': 7, 'Aug.': 8, 'Sept.': 9, 'Okt.': 10,
     'Nov.': 11, 'Dez.': 12}
Q = '''PREFIX jolux: <http://data.legilux.public.lu/resource/ontology/jolux#>
SELECT ?d ?f WHERE { ?c jolux:isMemberOf <https://fedlex.data.admin.ch/eli/cc/1999/404> . ?c jolux:dateApplicability ?d .
 ?c jolux:isRealizedBy ?e . ?e jolux:language <http://publications.europa.eu/resource/authority/language/DEU> .
 ?e jolux:isEmbodiedBy ?m . ?m jolux:isExemplifiedBy ?f } ORDER BY ?d'''


def git(repo, *a, env=None):
    return subprocess.run(['git', '-C', str(repo), *a], check=True, capture_output=True, text=True, encoding='utf-8', env=env).stdout


def authors(repo):
    notes = json.loads((repo / 'landesrecht/1/101' / 'notes.json').read_text(encoding='utf-8'))['notes']
    by = {}
    for n in notes:
        for d, m, y in re.findall(r'in Kraft seit (\d+)\.\s*(\w+\.?)\s*(\d{4})', n['note']):
            if m in M:
                k = f'{y}-{M[m]:02d}-{int(d):02d}'
                for a in re.findall(r'AS (\d{4}) (\d+)', n['note'])[:1]:
                    by.setdefault(k, set()).add(a)
    return by


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True, type=Path)
    ap.add_argument('--work', required=True, type=Path)
    ap.add_argument('--offline', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    repo, work = a.repo.resolve(), a.work.resolve()
    (work / 'src' / 'pdf').mkdir(parents=True, exist_ok=True)
    if not a.offline:
        u = 'https://fedlex.data.admin.ch/sparqlendpoint?' + urllib.parse.urlencode({'query': Q})
        rows = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'Accept': 'application/sparql-results+json'}), timeout=60))
        for r in rows['results']['bindings']:
            d, f = r['d']['value'], r['f']['value']
            out = work / 'src' / 'pdf' / f'{d}.pdf'
            if f.endswith('.pdf') and d < '2021' and not out.exists():
                out.write_bytes(urllib.request.urlopen(urllib.request.Request(f, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read())
    first = git(repo, 'log', '--format=%H', '--reverse', '--', 'landesrecht/1/101', '101').split()[0]
    for sub, ref in (('v2021/101', first), ('out-de', 'HEAD')):
        d = work / sub
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        # Until 2026-12-17 the Constitution was 101/ at the top level; it is landesrecht/1/101/ since.
        at = 'landesrecht/1/101' if git(repo, 'ls-tree', '--name-only', ref, 'landesrecht/1/101').strip() else '101'
        for name in git(repo, 'ls-tree', '--name-only', f'{ref}:{at}').split():
            if name.endswith('.md') and name != 'README.md':
                (d / name).write_text(git(repo, 'show', f'{ref}:{at}/{name}'), encoding='utf-8', newline='\n')
    os.chdir(work)
    sys.path.insert(0, str(HERE))
    import hist  # noqa: E402
    hist.main()
    hd = work / 'hist'
    for d, (src, names) in FIX.items():
        for n in names:
            if (hd / src / n).exists():
                shutil.copy(hd / src / n, hd / d / n)
            else:
                (hd / d / n).unlink(missing_ok=True)
    by = authors(repo)
    dates = sorted(p.name for p in hd.iterdir() if p.is_dir())
    base = repo / 'landesrecht/1/101'
    current = {p.name: p.read_bytes() for p in base.glob('*.md') if p.name != 'README.md'}
    for k, d in enumerate(dates):
        files = {p.name: p.read_bytes() for p in (hd / d).glob('*.md')}
        for n in current:
            if n not in files and (base / n).exists():
                (base / n).unlink()
        for n, b in files.items():
            (base / n).write_bytes(b)
        if k == 0:
            author, subj = ('AS 1999 2556', 'as-1999-2556@fedlex.invalid'), 'BV: Stand am 2000-01-01 (Inkrafttreten)'
        else:
            refs = sorted(by.get(d, []))
            if refs:
                author = (', '.join(f'AS {y} {n}' for y, n in refs), '-'.join(f'as-{y}-{n}' for y, n in refs) + '@fedlex.invalid')
            else:
                author = ('Bundeskanzlei (Fedlex)', 'bk@fedlex.invalid')
            subj = f'BV: Stand am {d}'
        commit(repo, d, author, subj, a.dry_run, kind='constitution' if k == 0 else 'amendment')
    for n in list(base.glob('*.md')):
        if n.name != 'README.md' and n.name not in current:
            n.unlink()
    for n, b in current.items():
        (base / n).write_bytes(b)
    commit(repo, '2026-03-08', ('Bundeskanzlei (Fedlex)', 'bk@fedlex.invalid'),
           'BV: geltender Text wiederhergestellt (nach den Fassungen 2000-2020)', a.dry_run, kind='constitution', current=True)


def commit(repo, day, author, subj, dry, kind, current=False):
    git(repo, 'add', '-A', '--', 'landesrecht/1/101/*.md', 'tools/constitution/history2000')
    if subprocess.run(['git', '-C', str(repo), 'diff', '--cached', '--quiet']).returncode == 0:
        print('no change:', subj)
        return
    if current:
        body = ('The text in force today, as in 101/ before the 2000-2020 versions were added: Fedlex XML of 1 January 2021\n'
                'and the amendments committed since (last: BBl 2025 2885, accepted 8 March 2026).')
        src = 'https://fedlex.data.admin.ch/eli/cc/1999/404/20240303/de'
    else:
        body = (f'Bundesverfassung (SR 101) wie in der Systematischen Rechtssammlung am {day} anwendbar, aus der PDF-Fassung\n'
                'von Fedlex (vor 2021 gibt es keine XML-Fassung). Unchanged articles carry the text of the next later\n'
                'version; changed ones are read from this PDF. Reproduce: tools/constitution/history2000/run.py')
        src = f'https://fedlex.data.admin.ch/eli/cc/1999/404/{day.replace("-", "")}/de'
    msg = f'{subj}\n\n{body}\n\nIn-force: {day}\nSource: {src}\nKind: {kind}\n'
    if dry:
        print('dry:', subj, author[0])
        return
    env = dict(os.environ, GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1], GIT_AUTHOR_DATE=f'{day}T12:00:00+01:00',
               GIT_COMMITTER_NAME=COMMITTER[0], GIT_COMMITTER_EMAIL=COMMITTER[1],
               GIT_COMMITTER_DATE=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+00:00'))
    git(repo, '-c', f'user.name={COMMITTER[0]}', '-c', f'user.email={COMMITTER[1]}', 'commit', '-q', '-m', msg, env=env)
    print(git(repo, 'rev-parse', 'HEAD').strip()[:10], subj, author[0])


if __name__ == '__main__':
    main()
