# Structure

Swiss federal law: the 5,874 acts of the Systematic Compilation (Systematische Rechtssammlung, SR) in its two parts,
`landesrecht/` (domestic law, SR 1 to 9) and `internationales-recht/` (international law, SR 0), each grouped by the
first group of the SR number, as Fedlex arranges them. The Labour Act, SR 822.11, is `landesrecht/8/822.11/`; the
European Convention on Human Rights, SR 0.101, is `internationales-recht/0.1/0.101/`.

## Top-level folders

- `landesrecht/`: domestic law, 2,642 acts, one folder per first digit of the SR number:
  - `1/` Staat – Volk – Behörden (311; the Federal Constitution is `landesrecht/1/101/`)
  - `2/` Privatrecht – Zivilrechtspflege – Vollstreckung (144)
  - `3/` Strafrecht – Strafrechtspflege – Strafvollzug (71)
  - `4/` Schule – Wissenschaft – Kultur (580)
  - `5/` Landesverteidigung (152)
  - `6/` Finanzen (212)
  - `7/` Öffentliche Werke – Energie – Verkehr (335)
  - `8/` Gesundheit – Arbeit – Soziale Sicherheit (440)
  - `9/` Wirtschaft – Technische Zusammenarbeit (397)
- `internationales-recht/`: international law, 3,232 acts, one folder per first group of the SR number:
  - `0.1/` Internationales Recht im Allgemeinen (593)
  - `0.2/` Privatrecht – Zivilrechtspflege – Vollstreckung (182)
  - `0.3/` Strafrecht – Rechtshilfe (296)
  - `0.4/` Schule – Wissenschaft – Kultur (185)
  - `0.5/` Krieg und Neutralität (99)
  - `0.6/` Finanzen (506)
  - `0.7/` Öffentliche Werke – Energie – Verkehr (558)
  - `0.8/` Gesundheit – Arbeit – Soziale Sicherheit (340)
  - `0.9/` Wirtschaft – Technische Zusammenarbeit (473)
- `data/`: tables the tools read (`erlasse.json`: every act with its SR number, folder name, title and version
  counts; `versionen.json`: every version with its Fedlex link; `paths.json`: each act's folder, by the name its
  folder had at the top of the repository until 2026-12-17, with the rules for a new act's folder, in the form
  the shared publisher reads) and the completeness chart.
- `tools/`: the build, append, check and reading scripts (`stand_am.py` reads an act on a given day;
  `constitution/` holds the scripts that added the Constitution's history and its other languages).
- `vulnerabilities/` and `visualisations/`: placeholders, each with a `README.md`.

Path patterns:

- `landesrecht/<first digit>/<act>/art-NNN.md` for SR 1 to 9, `internationales-recht/0.<first digit>/<act>/art-NNN.md`
  for SR 0.
- `<act>` is the SR number (`822.11`, `0.101`). An act whose SR number passed to another act is named by its ELI
  (`eli-2000-10`) and sits in the group of the SR number `data/erlasse.json` records for it
  (`internationales-recht/0.1/eli-2000-10/`, SR 0.101.2).

Until 2026-12-17 every act folder was at the top of the repository (`822.11/`, `0.101/`, `eli-2000-10/`). The commit
`Layout: Landesrecht in landesrecht/, international law in internationales-recht/` moved them, file for file, with no
change to any text, so commits and tags before it, and the `future` branch (last built 2026-10-28), hold the old paths:
`git log --follow landesrecht/8/822.11/art-046.md` follows a file across the move, and `tools/stand_am.py` reads either
layout.

## Inside an act folder

- `README.md`: the act's title, SR number, Fedlex link and its articles.
- `art-001.md`, `art-046a.md`, `art-012bis.md`, ...: one file per article, the number padded to three digits; each
  paragraph is one line.
- `praeambel.md`: the preamble or ingress, where the act has one.
- `landesrecht/1/101/` also holds `notes.json` (Fedlex's footnotes) and the French, Italian and Romansh texts in
  `fr/`, `it/` and `rm/`.

## Top-level files

- `README.md` (German) and `README.en.md` (English): what the repository is, the commands, how changes are credited.
- `erlasse.csv`: the amending acts (AS) with their adoption, publication and in-force dates.
- `corpus.json`: describes the corpus for tools that read several Lexifina law repositories.
- `REPRODUCE.md`: how the history was built and checked.
- `LICENSE`.

## Branches and dates

`main` holds the law in force on the build day; `future` holds changes adopted but not yet in force. Each commit is
dated noon in Zurich on the day its change took effect, with the `In-force:` trailer giving the day. Read one act with
`git log -- landesrecht/8/822.11 822.11` (both paths, for the commits before the move) or
`python tools/stand_am.py <date> <SR number> [article]`.
