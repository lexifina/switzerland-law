import re, sys, pickle, os
from pathlib import Path
import pdfart

def key(s):
    s = re.sub(r'(?m)^\s*(#+|-)\s', ' ', s)
    return re.sub(r'[\s\-­‑\x02|]', '', s)

def pdfkey(a):
    t, h, b = a
    return key(t + ' ' + h + ' ' + ' '.join(x[3] for x in b))

def load(pdf):
    c = pdf + '.pkl'
    if os.path.exists(c):
        return pickle.load(open(c, 'rb'))
    a = pdfart.parse(pdf); pickle.dump(a, open(c, 'wb')); return a

if __name__ == '__main__':
    a = load(sys.argv[1]); d = Path(sys.argv[2])
    files = sorted(p.name for p in d.glob('art-*.md'))
    print('only pdf', sorted(set(a) - set(files)), 'only md', sorted(set(files) - set(a)))
    bad = [n for n in files if n in a and pdfkey(a[n]) != key(d.joinpath(n).read_text(encoding='utf-8'))]
    print(len(files) - len(bad), '/', len(files), 'match; bad', bad[:30])
    for n in bad[:int(sys.argv[3]) if len(sys.argv) > 3 else 2]:
        x, y = pdfkey(a[n]), key(d.joinpath(n).read_text(encoding='utf-8'))
        i = next((i for i in range(min(len(x), len(y))) if x[i] != y[i]), min(len(x), len(y)))
        print(n, 'pdf:', x[max(0, i-30):i+50]); print(n, 'md :', y[max(0, i-30):i+50])
