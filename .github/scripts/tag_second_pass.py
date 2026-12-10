#!/usr/bin/env python3
"""Second pass over the topic tags: add what the per-topic keyword match leaves out.

Preview: python3 .github/scripts/tag_second_pass.py --abstracts abstracts.json
Apply:   python3 .github/scripts/tag_second_pass.py --abstracts abstracts.json --write
Fetch:   python3 .github/scripts/tag_second_pass.py --abstracts abstracts.json --fetch

The first pass tags a topic when its keywords appear in the title or at least
twice in the abstract. It matches each topic on its own words, which leaves
three kinds of gap. This pass closes them, in this order:

1. VLA models, a topic of its own: vision-language-action papers rarely say
   which of the other topics they belong to.
2. Phrases that name a topic but were not among its keywords (PHRASES below).
3. Topics that are kinds of another topic (IMPLIES below): a bimanual or
   dexterous-hand paper is a manipulation paper even if it never says so.

Rules 1 and 2 use the first pass's own test: the phrase is in the title, or
it is mentioned at least twice in the abstract. papers.json stores no
abstracts, so they are read from a local cache (--abstracts), which --fetch
fills from the arXiv API. Without the cache only titles are checked.

The pass only adds tags. It never removes one, it leaves every other field
alone, and running it again changes nothing. Every added tag is printed with
the rule that added it.
"""

import argparse
import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


DATA = Path(__file__).resolve().parents[2] / "papers.json"

VLA = "VLA models"
# "Vision-Language-Action (VLA)" is one mention, not two. In a title, a model named after the family (StarVLA, VLA-JEPA) counts too.
VLA_MENTION = re.compile(r"vision[\s-]*language[\s-]*action(?:\s+models?)?(?:\s*\(\s*VLAs?\s*\))?|\bVLAs?\b", re.IGNORECASE)
VLA_NAME = re.compile(r"(?<![A-Z])VLAs?(?![a-z]|D\b)")
# An abstract can mention VLAs twice only to set itself apart from them ("Unlike VLAs, WAMs ..."). A paper whose title
# names the other family is not a VLA paper on the strength of its abstract alone.
VLA_CONTRAST = re.compile(r"world[\s-]action models?|\bWAMs?\b", re.IGNORECASE)

# topic -> phrases that name it outright. Kept narrow on purpose: a broad word ("exploration", "whole-body") tags the wrong papers.
PHRASES = {
    "Sim-to-real": r"sim[\s-]*and[\s-]*real|real[\s-]*to[\s-]*sim|real2sim|sim[\s-]*to[\s-]*real|sim2real|simulation[\s-]to[\s-]real(?:ity)?|reality gap",
    "World models": r"world simulators?|neural simulators?|world[\s-]action models?",
    "Safety": r"failure detection|adversarial (?:attacks?|patch(?:es)?|examples?|textures?|perturbations?|robustness)|jailbreak\w*|backdoor\w*",
    "Medical & surgical": r"ultrasound|catheter\w*|endovascular|needle (?:insertion|steering)|endoscop\w+|laparoscop\w+",
    "Mobile manipulation": r"whole[\s-]body (?:mobile )?manipulation|loco[\s-]?manipulation",
}
PHRASES = {topic: re.compile(expression, re.IGNORECASE) for topic, expression in PHRASES.items()}

# a paper tagged with the key is also tagged with the value
IMPLIES = {"Bimanual": "Manipulation", "Dexterous hands": "Manipulation", "Mobile manipulation": "Manipulation"}


def fetch(ids, cache_path):
    """Fill the abstract cache from the arXiv API, 100 papers a request, three seconds apart. Resumable."""
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    todo = [i for i in ids if i not in cache]
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for k in range(0, len(todo), 100):
        url = "https://export.arxiv.org/api/query?max_results=100&id_list=" + ",".join(todo[k:k + 100])
        request = urllib.request.Request(url, headers={"User-Agent": "abstract-cache/1.0 (python-urllib)"})
        root = ET.fromstring(urllib.request.urlopen(request, timeout=60).read())
        for entry in root.findall("a:entry", ns):
            match = re.search(r"abs/([^v]+)(v\d+)?$", entry.findtext("a:id", "", ns))
            if match:
                cache[match.group(1)] = {"t": " ".join(entry.findtext("a:title", "", ns).split()), "s": " ".join(entry.findtext("a:summary", "", ns).split())}
        cache_path.write_text(json.dumps(cache, ensure_ascii=False))
        print(f"{len(cache):,} of {len(ids):,} abstracts cached")
        time.sleep(3.1)
    return cache


def named(pattern, title, abstract):
    """The first pass's test: in the title, or at least twice in the abstract. Returns where it was found, or None."""
    if pattern.search(title):
        return "title"
    count = len(pattern.findall(abstract))
    return f"abstract x{count}" if count >= 2 else None


def second_pass(paper, abstract):
    """Apply the three rules to one paper record, in place. Returns the (topic, rule) pairs it added."""
    topics = list(paper.get("g") or [])
    title, added = paper["t"], []

    def add(topic, rule, lead=False):
        if topic in topics:
            return
        topics.insert(0, topic) if lead else topics.append(topic)
        added.append((topic, rule))

    where = "title" if VLA_NAME.search(title) else named(VLA_MENTION, title, abstract)
    if where and where != "title" and VLA_CONTRAST.search(title):
        where = None
    if where:
        add(VLA, f"VLA in {where}")
    for topic, pattern in PHRASES.items():
        where = named(pattern, title, abstract)
        if where:
            add(topic, f"phrase in {where}")
    for child, parent in IMPLIES.items():
        if child in topics:
            # Manipulation leads the topic list wherever it appears
            add(parent, f"implied by {child}", lead=True)
    paper["g"] = topics
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--abstracts", type=Path, help="local cache of arXiv abstracts (JSON: id -> {t, s})")
    parser.add_argument("--fetch", action="store_true", help="fill the abstract cache from the arXiv API first")
    parser.add_argument("--write", action="store_true", help="apply tags to papers.json")
    parser.add_argument("--list", type=Path, help="also write every added tag to this tab-separated file")
    args = parser.parse_args()
    data = json.loads(DATA.read_text())
    papers = data["papers"]
    abstracts = {}
    if args.abstracts:
        abstracts = fetch([p["i"] for p in papers], args.abstracts) if args.fetch else json.loads(args.abstracts.read_text())
    have = sum(p["i"] in abstracts for p in papers)
    print(f"abstracts for {have:,} of {len(papers):,} papers" + ("" if have else " (titles only)"))

    added = []  # (paper, topic, rule)
    for paper in papers:
        before = paper.get("g") or []
        for topic, rule in second_pass(paper, abstracts.get(paper["i"], {}).get("s", "")):
            added.append((paper, topic, rule))
        if not args.write:
            paper["g"] = before

    by_topic = Counter(topic for _, topic, _ in added)
    totals = Counter(t for p in papers for t in (p.get("g") or []))
    print(f"\n{len(added):,} tags {'added' if args.write else 'to add'} on {len({p['i'] for p, _, _ in added}):,} papers")
    for topic, n in by_topic.most_common():
        before = totals[topic] - (n if args.write else 0)
        rules = Counter(rule.split(" x")[0] for _, t, rule in added if t == topic)
        print(f"  {topic:22} {before:>6,} -> {before + n:>6,}   " + ", ".join(f"{k}: {v}" for k, v in rules.most_common()))
    if args.list:
        rows = sorted(added, key=lambda x: (x[1], -x[0]["c"]))
        args.list.write_text("topic\trule\tcitations\tarxiv\ttitle\n" + "".join(f"{t}\t{r}\t{p['c']}\t{p['i']}\t{p['t']}\n" for p, t, r in rows))
    if args.write:
        # same layout as the other tagging script: one record per line
        records = ",\n".join(json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in papers)
        DATA.write_text('{"meta":' + json.dumps(data["meta"], ensure_ascii=False) + ',\n"papers":[\n' + records + '\n]}\n')


if __name__ == "__main__":
    main()
