"""Adds the Romansh text of the Federal Constitution (SR 101) to the switzerland-law repository as 101/rm/
(append-only: one new commit on main).

    python -X utf8 languages_rm.py --repo DIR [--src DIR] [--offline] [--dry-run]

Fedlex publishes the Federal Constitution in Romansh as an information translation (Art. 70 para. 1 of the
Constitution: Romansh is a partially official language; the translation has no legal force, the German, French and
Italian texts being authentic). The script reads Fedlex's Romansh Akoma Ntoso XML of the consolidation in force on
3 March 2024 (the latest Romansh consolidation Fedlex holds; the same date as 101/fr and 101/it before the decree of
17 September 2025), writes one Markdown file per article in the layout of 101/ (same file names; footnotes left out),
and commits it dated 2024-03-03. Fedlex has no Romansh text of the decree FF 2025 2885, so Art. 99 para. 1bis and 2bis
(in force 8 March 2026) are not in this version.

Check: for every file the characters (whitespace and Markdown markers aside) equal the XML text of the article
(footnotes excluded), and the article set equals that of 101/. The script stops if either check fails.
It reuses the converter of languages.py (same directory).
"""
import argparse
import hashlib
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('languages', HERE / 'languages.py')
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)

XML = L.FS + 'cc/1999/404/20240303/rm/xml/fedlex-data-admin-ch-eli-cc-1999-404-20240303-rm-xml-8.xml'
CONS = 'https://fedlex.data.admin.ch/eli/cc/1999/404/20240303/rm'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True, type=Path)
    ap.add_argument('--src', type=Path)
    ap.add_argument('--offline', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    src = a.src or a.repo.parent / 'src'
    src.mkdir(exist_ok=True)
    raw = L.fetch(XML, src / 'bv-20240303-rm.xml', a.offline)
    files, words = L.convert(raw)
    bad = [n for n, md in files.items() if ''.join(L.md_words(md)) != ''.join(words[n])]
    assert not bad, bad[:5]
    de = sorted(p.name for p in (a.repo / 'landesrecht/1/101').glob('art-*.md'))
    assert sorted(n for n in files if n.startswith('art-')) == de
    print(f'rm: {len(files)}/{len(files)} files match the XML character for character; article set equals 101/')
    d = a.repo / 'landesrecht/1/101' / 'rm'
    d.mkdir(exist_ok=True)
    for n, md in files.items():
        (d / n).write_text(md, encoding='utf-8', newline='\n')
    sha = hashlib.sha256(raw).hexdigest()
    (d / 'README.md').write_text(
        '# Constituziun federala da la Confederaziun svizra dals 18 d’avrigl 1999\n\n'
        f'SR 101 · Rumantsch · <{CONS}>\n\n'
        'Romansh text of the Federal Constitution as published by Fedlex. Romansh is a partially official language of the '
        'Confederation (Art. 70 para. 1 of the Constitution); Fedlex states that the Romansh text is a translation for '
        'information without legal force, the German text in 101/ and the French and Italian texts in 101/fr and 101/it '
        'being authentic. One file per article, same file names as 101/; footnotes are in 101/notes.json (German).\n\n'
        f'Source: Fedlex Akoma Ntoso XML of the consolidation of 3 March 2024 (<{XML}>, sha256 {sha}), retrieved 2026-12-11. '
        'Fedlex holds no Romansh text of the decree of 17 September 2025 (FF 2025 2885), so Art. 99 para. 1bis and 2bis '
        '(in force 8 March 2026) are not in this version. Reproduce: `python -X utf8 tools/constitution/languages_rm.py --repo .`\n',
        encoding='utf-8', newline='\n')
    L.commit(a.repo, [str(d), 'tools/constitution/languages_rm.py'], ('Bundeskanzlei (Fedlex)', 'bk@fedlex.invalid'), '2024-03-03',
             'BV: rätoromanischer Text (Stand 3. März 2024)\n\n'
             'Romansh text of the Federal Constitution, consolidation of 3 March 2024 from Fedlex XML, one file per\n'
             'article under 101/rm/ (same names as 101/), checked character for character against the XML.\n'
             'Reproduce: python -X utf8 tools/constitution/languages_rm.py --repo .\n\n'
             'In-force: 2024-03-03\nSource: https://fedlex.data.admin.ch/eli/cc/1999/404/20240303/rm\nKind: translation-official',
             a.dry_run)


if __name__ == '__main__':
    main()
