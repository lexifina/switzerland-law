"""Build SR 101 article texts for each Fedlex PDF version 2000-2020, chaining back from the 2021-01-01 text.
    python -X utf8 hist.py            -> writes hist/<date>/*.md and hist/report.json
Unchanged articles (same characters, whitespace/hyphens aside) take the text of the next later version;
changed or added ones are rendered from the PDF.
"""
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import keycmp  # noqa: E402
import pdfart  # noqa: E402

pdfart.load_dict('v2021/101', 'out-de')


def k2(s):
    return re.sub(r'(?<=\D)1\.(?=[A-ZÄÖÜ])', '', keycmp.key(s))


def tidy(txt):
    """The PDFs print the final provisions of the decree of 18 Dec 1998 after the last article; the 101/ layout
    (from the XML) keeps only the line 'Datum des Inkrafttretens: 1. Januar 2000' there."""
    m = re.search(r'\n\n(  - )?Schlussbestimmungen des Bundesbeschlusses vom 18\. Dezember 1998\n', txt)
    if not m:
        return txt
    rest = txt[m.start():]
    txt = txt[:m.start()]
    d = re.search(r'Datum des Inkrafttretens: ?1\. Januar 2000', rest)
    if d:
        txt += '\n\n  - Datum des Inkrafttretens: 1. Januar 2000'
    return txt + '\n'


def main():
    dates = sorted(p.stem for p in Path('src/pdf').glob('*.pdf') if p.stem < '2021')
    known = {p.name: p.read_text(encoding='utf-8') for p in Path('v2021/101').glob('*.md') if p.name != 'README.md'}
    report = {}
    out = Path('hist')
    shutil.rmtree(out, ignore_errors=True)
    for d in reversed(dates):
        a = keycmp.load(f'src/pdf/{d}.pdf')
        cur = {'praeambel.md': known['praeambel.md']}
        changed, added = [], []
        for n, art in a.items():
            pk = k2(keycmp.pdfkey(art))
            if n in known and (pk == k2(known[n]) or k2(tidy(pdfart.render(art))) == k2(known[n])):
                cur[n] = known[n]
            else:
                txt = tidy(pdfart.render(art))
                if len(art[2]) == 0 or re.search(r'^# Art\. \S+ ?\n\n…', txt):
                    continue
                cur[n] = txt
                (changed if n in known else added).append(n)
        removed = sorted(set(known) - set(cur))
        report[d] = {'changed': sorted(changed), 'added': sorted(added), 'removed': removed}
        print(d, len(cur) - 1, 'changed', sorted(changed), 'added', sorted(added), 'removed', removed)
        dd = out / d
        dd.mkdir(parents=True)
        for n, t in cur.items():
            (dd / n).write_text(t, encoding='utf-8', newline='\n')
        known = cur
    (out / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
