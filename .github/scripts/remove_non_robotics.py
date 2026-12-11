#!/usr/bin/env python3
"""Take the papers that are not about robots off the list.

Preview: python3 .github/scripts/remove_non_robotics.py --categories categories.json --abstracts abstracts.json
Apply:   python3 .github/scripts/remove_non_robotics.py --categories categories.json --abstracts abstracts.json --write

The first list was chosen by keywords, and a paper cross-listed to cs.RO or mentioning robots once got in on
them: a survey of language-model reasoning, a text-to-CAD benchmark, a human-motion generator. selection.py's
is_robotics() is the test: a paper stays if arXiv files it under cs.RO first, or its title names robots, or its
abstract speaks of them at least twice (cross-listed to cs.RO) or three times (otherwise).

papers.json stores neither categories nor abstracts, so both are read from local caches made from the arXiv API:
--categories maps an arXiv id to its categories, primary first; --abstracts maps it to {t, s}.

The removed papers are recorded in .github/data/removed.json with their titles, so the choice can be checked
and undone, and so the daily update does not list them again. A paper with votes is never removed by this script.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import selection  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA, VOTES, REMOVED = ROOT / "papers.json", ROOT / "votes.json", ROOT / ".github" / "data" / "removed.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--categories", type=Path, required=True)
    parser.add_argument("--abstracts", type=Path, required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    cats = json.loads(args.categories.read_text())
    abstracts = json.loads(args.abstracts.read_text())
    data = json.loads(DATA.read_text(encoding="utf-8"))
    votes = json.loads(VOTES.read_text(encoding="utf-8")).get("votes", {}) if VOTES.exists() else {}
    keep, gone, unknown = [], [], 0
    for p in data["papers"]:
        c = cats.get(p["i"])
        if not c or p["i"] not in abstracts:
            unknown += 1          # nothing known about it: leave it alone
            keep.append(p)
        elif votes.get(p["i"]) or selection.is_robotics(p["t"], abstracts[p["i"]]["s"], c[0], c):
            keep.append(p)
        else:
            gone.append(p)
    for p in sorted(gone, key=lambda p: -p["c"])[:40]:
        print(f'{p["i"]}  {p["c"]:>4} citations  [{", ".join(cats[p["i"]][:2])}]  {p["t"][:90]}')
    print(f"\n{len(gone):,} of {len(data['papers']):,} papers {'removed' if args.write else 'would be removed'}; {unknown} left alone for lack of information")
    if args.write and gone:
        old = json.loads(REMOVED.read_text(encoding="utf-8")) if REMOVED.exists() else {"papers": {}}
        old["rule"] = "not a robotics paper by selection.is_robotics()"
        old["papers"].update({p["i"]: p["t"] for p in gone})
        REMOVED.parent.mkdir(parents=True, exist_ok=True)
        REMOVED.write_text(json.dumps(old, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")
        data["papers"] = keep
        records = ",\n".join(json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in keep)
        DATA.write_text('{"meta":' + json.dumps(data["meta"], ensure_ascii=False) + ',\n"papers":[\n' + records + '\n]}\n', encoding="utf-8")


if __name__ == "__main__":
    main()
