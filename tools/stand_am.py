"""Prints an act, or one article of it, as it stood on a given day, from this repository's history.

    python tools/stand_am.py 2021-06-01 101 197      # Art. 197 of the Constitution (SR 101) on 1 June 2021
    python tools/stand_am.py 2024-07-01 281.1        # every article of the SchKG (SR 281.1) in force on 1 July 2024

Each commit is dated the day its change took effect, so the text in force on a day is the last commit on or before
it. Changes adopted but not yet in force are on the branch "future"; a date after today reads from there.
"""
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path


def git(*args: str) -> str:
    return subprocess.run(['git', *args], capture_output=True, text=True, encoding='utf-8', check=True).stdout


SR = re.compile(r'[0-9.]+[a-z]?')


def folder(act: str) -> str:
    """An act's folder: landesrecht/<first digit>/<act> for SR 1 to 9, internationales-recht/0.<first digit>/<act> for
    SR 0. An act named by its ELI goes by the SR number data/erlasse.json records for it. Until 2026-12-17 every act
    folder was at the top of the repository, so commits before then hold it there."""
    sr = act
    if not SR.fullmatch(act):
        rows = json.loads((Path(__file__).resolve().parents[1] / 'data' / 'erlasse.json').read_text(encoding='utf-8'))
        sr = next((r['sr'] for r in rows if r['slug'] == act and r.get('sr')), '')
    if sr.startswith('0.'):
        return f'internationales-recht/{sr[:3]}/{act}'
    return f'landesrecht/{sr[:1]}/{act}' if sr[:1].isdigit() else act


def folder_at(commit: str, act: str) -> str:
    """The act's folder in a given commit: its folder now, or the top-level one before the move."""
    return folder(act) if git('ls-tree', '--name-only', commit, folder(act)).strip() else act


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    day, act = sys.argv[1], sys.argv[2]
    dt.date.fromisoformat(day)
    branch = 'future' if day > dt.date.today().isoformat() and git('branch', '--list', 'future').strip() else 'main'
    # Commits are dated noon in Zurich on the day a change took effect. Read each commit's day in its own time zone
    # and take the newest on or before the day asked for. Merges are skipped: the merge of main into future is
    # dated the build day but already holds the later changes.
    commit = ''
    for line in git('log', '--no-merges', '--format=%H %ad', '--date=format:%Y-%m-%d', branch, '--', folder(act), act).splitlines():
        h, d = line.split()
        if d <= day:
            commit = h
            break
    if not commit:
        sys.exit(f'{act} is not in the record on {day}.')
    where = folder_at(commit, act)
    if len(sys.argv) > 3:
        key = sys.argv[3]
        m = re.fullmatch(r'(\d+)([a-z]*)', key)
        name = f'art-{int(m.group(1)):03d}{m.group(2)}.md' if m else f'{key}.md'
        try:
            print(git('show', f'{commit}:{where}/{name}'))
        except subprocess.CalledProcessError:
            sys.exit(f'Art. {key} was not in force on {day}.')
        return
    files = [f for f in git('ls-tree', '--name-only', commit, f'{where}/').split() if f.endswith('.md') and not f.endswith('README.md')]
    for f in files:
        print(git('show', f'{commit}:{f}'))


if __name__ == '__main__':
    main()
