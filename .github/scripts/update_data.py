#!/usr/bin/env python3
"""Keep the leaderboard's data current: add the papers it does not have yet, then refresh every paper's figures.

Run by .github/workflows/update-data.yml once a day. By hand:

    python3 .github/scripts/update_data.py --dry-run     # fetch, report, write the files here; no commit
    python3 .github/scripts/update_data.py               # fetch, commit and push

Step 1, new papers. arXiv is asked for (a) the cs.RO papers submitted since the day the list last reached
(meta.through), a few days back to catch late announcements, (b) papers in neighbouring categories from the
same days that speak of robots, and (c) the year's papers that carry a phrase added to the selection after
the first snapshot. A candidate is listed when selection.py finds it is a robotics paper and selects it; first_pass_topics.py,
tag_agentic_robotics.py and tag_second_pass.py give it its topics. Withdrawn papers are left out. A paper
already listed is never removed or re-tagged.

Step 2, figures. For every paper: co (OpenAlex citations), cs (Semantic Scholar citations), c (the higher
of the two) and s (stars of the repository in h). A paper without an organization gets the last author's
institution from OpenAlex once OpenAlex knows it. Nothing else in a record is touched.

Then meta.asof (the day of the figures) and meta.through (the last day of papers covered) move, and the
sentences in the data note and the README that state those dates and the counts are rewritten.

The leaderboard covers papers first submitted in 2026. arXiv announces the last of them in the first days
of January, so the last run is on 5 January 2027; after that this script does nothing.

Sources and what they need
- arXiv API: no key.
- OpenAlex: OPENALEX_API_KEY (free). Without a key the daily allowance is shared by everyone behind the same
  address, which on a hosted runner means none is left. Papers OpenAlex files under a publisher's DOI are
  found once by title and remembered in .github/data/openalex_ids.json.
- Semantic Scholar: S2_API_KEY (free, optional). Without it the lookup is tried anonymously, which the
  service usually refuses; the papers it does not answer for keep their last known Semantic Scholar count.
- GitHub: GITHUB_TOKEN, for stars.

A paper or repository a source does not return keeps its last known figure. If a source returns far less
than expected, or the totals fall sharply, nothing is written: a bad day at a source must not reach the site.
"""

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_pass_topics  # noqa: E402
import selection  # noqa: E402
import tag_agentic_robotics as agentic  # noqa: E402
import tag_second_pass as second  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA, README = ROOT / "papers.json", ROOT / "README.md"
# arXiv id -> OpenAlex work id, for the papers OpenAlex files under another DOI; found once by title, reused every day
IDS = ROOT / ".github" / "data" / "openalex_ids.json"
# papers taken off the list as not being about robots; they are not listed again
REMOVED = ROOT / ".github" / "data" / "removed.json"
REPO = os.environ.get("GITHUB_REPOSITORY", "jiafei1224/top10robotlearning2026.github.io")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
YEAR = 2026
LAST_DAY = datetime.date(YEAR, 12, 31)
LAST_RUN = datetime.date(YEAR + 1, 1, 5)
UA = {"User-Agent": "top10-robot-learning-update/1.0"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
ATOM = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
NEIGHBOURS = ["cs.CV", "cs.LG", "cs.AI", "cs.CL", "cs.HC", "cs.MA", "cs.GR", "eess.SY", "eess.IV", "stat.ML"]
VENUE = re.compile(r"\b(ICRA|IROS|CoRL|RSS|NeurIPS|ICLR|ICML|CVPR|ECCV|ICCV|AAAI|IJCAI|HRI|WACV|ACL|EMNLP|SIGGRAPH)\s*'?((?:20)?2[5-8])\b")
ACCEPTED = re.compile(r"accepted|to appear|appear(?:s|ing)? (?:in|at)|published|presented at|proceedings|camera.ready|\boral\b|spotlight", re.IGNORECASE)
REPO_URL = re.compile(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")
URL = re.compile(r"https?://[^\s,;)>\]]+")


def request(url, body=None, headers=None, tries=5, raw=False):
    """GET or POST, with patience: these services throttle and hiccup."""
    data = None if body is None else json.dumps(body).encode()
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={**UA, **({"Content-Type": "application/json"} if data else {}), **(headers or {})})
            text = urllib.request.urlopen(req, timeout=90).read()
            return text if raw else json.loads(text)
        except urllib.error.HTTPError as e:
            detail = e.read()[:300].decode("utf-8", "replace")
            if "daily_budget" in detail:
                raise RuntimeError("OpenAlex: today's allowance is used up (set OPENALEX_API_KEY)") from None
            limited = e.code == 429 or (e.code == 403 and "rate limit" in detail.lower())
            if e.code in (400, 401, 403, 404) and attempt and not limited:
                raise RuntimeError(f"HTTP {e.code} from {url[:80]}: {detail[:120]}") from None
            # a service that says "slow down" is given real time: GitHub's secondary limit asks for a minute
            wait = 30 * (attempt + 1) if limited else 4 * (attempt + 1)
        except (urllib.error.URLError, TimeoutError, ValueError):
            wait = 4 * (attempt + 1)
        time.sleep(wait)
    raise RuntimeError(f"gave up on {url[:90]}")


# OpenAlex appends the country to company names ("Nvidia (United States)"); the list writes them plainly ("NVIDIA")
COUNTRIES = {"united states", "china", "canada", "germany", "japan", "south korea", "united kingdom", "france", "switzerland", "netherlands",
             "singapore", "india", "israel", "australia", "italy", "spain", "sweden", "norway", "denmark", "finland", "austria", "belgium",
             "ireland", "united arab emirates", "saudi arabia", "brazil", "russia", "turkey", "poland", "czechia", "portugal", "greece",
             "hungary", "slovenia", "mexico", "new zealand", "qatar", "luxembourg", "thailand", "vietnam", "malaysia", "indonesia"}
ALIASES = {"huawei technologies": "Huawei"}


def canonical(name, known):
    """The organization's name as the list already writes it. `known` maps lower-cased names in use to their spelling."""
    if name in known.values():
        return name
    m = re.match(r"^(.*\S)\s*\(([^()]*)\)$", name)
    plain = m.group(1) if m else name
    for candidate in (name, plain):
        if candidate.casefold() in known:
            return known[candidate.casefold()]
        if candidate.casefold() in ALIASES:
            return ALIASES[candidate.casefold()]
    return plain if m and m.group(2).casefold() in COUNTRIES else name


def norm_title(title):
    return re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKD", title).lower())


# ---------------------------------------------------------------- step 1: new papers

def arxiv(query, limit=4000):
    """All entries for an arXiv API query, newest first, 200 a request, three seconds apart."""
    out, start = [], 0
    while start < limit:
        url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({"search_query": query, "start": start, "max_results": 200, "sortBy": "submittedDate", "sortOrder": "descending"})
        entries = []
        for attempt in range(4):
            entries = ET.fromstring(request(url, raw=True)).findall("a:entry", ATOM)
            if entries or attempt == 3:
                break
            time.sleep(6 * (attempt + 1))  # the API sometimes answers with an empty page
        for e in entries:
            m = re.search(r"abs/([^v]+)(v\d+)?$", e.findtext("a:id", "", ATOM))
            if not m:
                continue
            text = lambda tag: " ".join((e.findtext(tag, "", ATOM) or "").split())
            out.append({
                "i": m.group(1), "t": text("a:title"), "abstract": text("a:summary"), "d": text("a:published")[:10],
                "authors": [" ".join(a.findtext("a:name", "", ATOM).split()) for a in e.findall("a:author", ATOM)],
                "comment": text("x:comment"), "journal": text("x:journal_ref"),
                "cats": [c.get("term") for c in e.findall("a:category", ATOM)],
                "primary": (e.find("x:primary_category", ATOM).get("term") if e.find("x:primary_category", ATOM) is not None else ""),
            })
        if len(entries) < 200:
            break
        start += 200
        time.sleep(3.1)
    return out


def candidates(data, today):
    """Papers arXiv has that the list does not, from the days the list has not covered yet."""
    through = datetime.date.fromisoformat(data["meta"].get("through") or data["meta"]["asof"])
    end = min(today - datetime.timedelta(days=1), LAST_DAY)
    start = max(datetime.date(YEAR, 1, 1), through - datetime.timedelta(days=4))
    window = f"submittedDate:[{start:%Y%m%d}0000 TO {end:%Y%m%d}2359]"
    year = f"submittedDate:[{YEAR}01010000 TO {end:%Y%m%d}2359]"
    found = {}
    queries = [f"cat:cs.RO AND {window}",
               "(" + " OR ".join("cat:" + c for c in NEIGHBOURS) + f") AND (all:robot OR all:robots OR all:robotic OR all:embodied OR all:humanoid) AND {window}"]
    queries += [f'all:"{phrase}" AND {year}' for phrase in selection.ADDED_PHRASES]
    for q in queries:
        got = arxiv(q)
        print(f"arXiv: {len(got):,} for {q[:70]}")
        for e in got:
            found.setdefault(e["i"], e)
        time.sleep(3.1)
    have = {p["i"] for p in data["papers"]}
    if REMOVED.exists():
        have |= set(json.loads(REMOVED.read_text(encoding="utf-8"))["papers"])
    return [e for e in found.values() if e["i"] not in have], end


def record(e):
    """A paper record in the file's layout, from an arXiv entry. The figures are filled in by step 2."""
    text = e["t"] + " " + e["abstract"]
    where = e["abstract"] + " " + e["comment"]
    links = [u.rstrip(".") for u in URL.findall(where) if "arxiv.org" not in u]
    repo = REPO_URL.search(where)
    # a venue is stated only when the paper says it was accepted or published there, not when it was merely submitted
    said = e["journal"] + (" " + e["comment"] if ACCEPTED.search(e["comment"]) and not re.search(r"submitted|under review|in submission", e["comment"], re.I) else "")
    venue = VENUE.search(said)
    p = {"i": e["i"], "t": e["t"], "a": e["authors"][0] if e["authors"] else "", "n": len(e["authors"]), "d": e["d"],
         "g": first_pass_topics.topics(e["t"], e["abstract"]), "c": 0, "cs": None, "co": None, "o": "", "cc": "", "os": "",
         "v": f"{venue.group(1)} 20{venue.group(2)[-2:]}" if venue else "", "k": links[0] if links else ""}
    if agentic.reason(p) and agentic.TOPIC not in p["g"]:
        p["g"].append(agentic.TOPIC)
    second.second_pass(p, e["abstract"])
    if repo:
        p.update({"h": f"{repo.group(1)}/{re.sub(r'\.git$', '', repo.group(2).rstrip('.'))}", "s": 0, "hs": "a"})
    return p


def new_papers(data, today):
    fresh, end = candidates(data, today)
    out, skipped = [], 0
    for e in fresh:
        if not (f"{YEAR}-01-01" <= e["d"] <= LAST_DAY.isoformat()):
            continue
        if re.search(r"withdrawn", e["comment"], re.I) or re.match(r"\s*this (paper|article|submission|manuscript) has been withdrawn", e["abstract"], re.I):
            skipped += 1
            continue
        if selection.is_robotics(e["t"], e["abstract"], e["primary"], e["cats"]) and selection.selected(e["t"], e["abstract"]):
            out.append(record(e))
    print(f"new papers: {len(out):,} selected of {len(fresh):,} not yet listed ({skipped} withdrawn)")
    return out, end


def merge(data, added):
    have = {p["i"] for p in data["papers"]}
    data["papers"] += [p for p in added if p["i"] not in have]


# ---------------------------------------------------------------- step 2: figures

def openalex(papers, key, known, searches=300):
    """arXiv id -> citations, and arXiv id -> the last author's institution for papers without an organization.

    Three passes: by arXiv DOI in bulk; by the OpenAlex ids in `known` in bulk; then, for some of the papers
    still missing, a search by exact title whose result is remembered in `known`."""
    auth = {"Authorization": "Bearer " + key} if key else {}
    found, orgs = {}, {}
    ids = [p["i"] for p in papers]
    need_org = {p["i"] for p in papers if not p.get("o")}
    names = {p["o"].casefold(): p["o"] for p in papers if p.get("o")}

    def take(i, work):
        found[i] = max(found.get(i, 0), work["cited_by_count"])
        last = (work.get("authorships") or [{}])[-1]
        inst = (last.get("institutions") or [None])[0]
        if i in need_org and inst and inst.get("display_name"):
            orgs[i] = (canonical(inst["display_name"], names), inst.get("country_code") or "")

    title_of = {p["i"]: norm_title(p["t"]) for p in papers}
    for k in range(0, len(ids), 50):
        batch = ids[k:k + 50]
        by_title = {title_of[i]: i for i in batch}
        fields = "doi,title,locations,cited_by_count" + (",authorships" if need_org & set(batch) else "")
        dois = "|".join("https://doi.org/10.48550/arxiv." + i for i in batch)
        res = request(f"https://api.openalex.org/works?per-page=100&select={fields}&filter=doi:{dois}", headers=auth)
        for w in res.get("results", []):
            # OpenAlex merges a preprint into its published version and then reports the publisher's DOI,
            # so the arXiv id is read from the DOI, else from the work's arXiv location, else from the title
            m = re.search(r"arxiv\.(\d{4}\.\d{4,5})", (w.get("doi") or "").lower())
            if not m:
                where = " ".join(f"{loc.get('landing_page_url') or ''} {loc.get('pdf_url') or ''}" for loc in w.get("locations") or [])
                m = re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", where)
            i = m.group(1) if m else by_title.get(norm_title(w.get("title") or ""))
            if i in by_title.values():
                take(i, w)
        time.sleep(0.12)
    by_doi = len(found)

    remembered = [(i, known[i]) for i in ids if i not in found and i in known]
    back = {w: i for i, w in remembered}
    for k in range(0, len(remembered), 50):
        works = "|".join(w for _, w in remembered[k:k + 50])
        res = request(f"https://api.openalex.org/works?per-page=100&select=id,cited_by_count,authorships&filter=ids.openalex:{works}", headers=auth)
        for w in res.get("results", []):
            i = back.get(w["id"].rsplit("/", 1)[-1])
            if i:
                take(i, w)
        time.sleep(0.12)
    by_id = len(found) - by_doi

    # A search costs ten times a lookup and a new key may spend little in any five minutes, so only papers that
    # had a count before are searched for, the most cited first, a few hundred a run, three seconds apart.
    missing = [p for p in papers if p["i"] not in found and p.get("co") is not None]
    rest = sorted(missing, key=lambda p: -p["c"])[:searches]
    by_title = 0
    for p in rest:
        phrase = re.sub(r"[^\w\s.-]", " ", p["t"]).strip()
        try:
            res = request("https://api.openalex.org/works?per-page=10&select=id,title,cited_by_count,publication_year,authorships&filter=title.search:" + urllib.parse.quote(f'"{phrase}"'), headers=auth, tries=3)
        except RuntimeError as e:
            if "allowance" in str(e):
                break
            continue
        same = [w for w in res.get("results", []) if norm_title(w.get("title") or "") == norm_title(p["t"]) and (w.get("publication_year") or YEAR) >= YEAR - 1]
        if same:
            best = max(same, key=lambda w: w["cited_by_count"])
            known[p["i"]] = best["id"].rsplit("/", 1)[-1]
            take(p["i"], best)
            by_title += 1
        time.sleep(3.1)
    print(f"OpenAlex: of {len(ids):,} papers, {by_doi:,} found by arXiv DOI, {by_id:,} by remembered id, {by_title:,} of {len(rest):,} searched by title; "
          f"{len(missing) - by_title:,} that had a count before are still to find; {len(orgs):,} organizations filled in")
    print("  still to find, most cited:", [(p["i"], p["c"]) for p in sorted((p for p in missing if p["i"] not in found), key=lambda p: -p["c"])[:8]])
    return found, orgs


def semantic_scholar(papers, key):
    """arXiv id -> citations, 500 papers a request, the most cited first.

    With a key every paper is looked up. Without one the service shares a single allowance among all
    anonymous callers and usually refuses: the lookup is tried anyway, stops at the first batch that is
    refused four times, and whatever came back is used."""
    found = {}
    ids = [p["i"] for p in sorted(papers, key=lambda p: -p["c"])]
    began = time.time()
    chunks = [ids[k:k + 500] for k in range(0, len(ids), 500)]
    if not key and len(chunks) > 2:
        # an anonymous run gets through a batch or two: always the 500 most cited, then a different part each day
        turn = datetime.date.today().toordinal() % (len(chunks) - 1)
        chunks = chunks[:1] + chunks[1 + turn:] + chunks[1:1 + turn]
    for batch in chunks:
        if not key and time.time() - began > 25 * 60:
            break  # anonymous lookups wait a lot; half an hour of that is enough for one day
        try:
            res = request("https://api.semanticscholar.org/graph/v1/paper/batch?fields=citationCount", {"ids": ["ARXIV:" + i for i in batch]},
                          {"x-api-key": key} if key else {}, tries=5 if key else 4)
        except RuntimeError:
            if key:
                raise
            break
        for i, w in zip(batch, res):
            if w and w.get("citationCount") is not None:
                found[i] = w["citationCount"]
        time.sleep(1.1 if key else 3)
    print(f"Semantic Scholar ({'with a key' if key else 'anonymous'}): {len(found):,} of {len(ids):,} papers" + ("" if key or len(found) else "; refused today, keeping the last known counts"))
    return found


def github_stars(papers, token):
    repos = sorted({p["h"] for p in papers if p.get("h")})
    found = {}
    for k in range(0, len(repos), 50):
        batch = repos[k:k + 50]
        parts = []
        for n, full in enumerate(batch):
            owner, _, name = full.partition("/")
            parts.append(f"r{n}: repository(owner: {json.dumps(owner)}, name: {json.dumps(name)}) {{ stargazerCount }}")
        res = request("https://api.github.com/graphql", {"query": "{ " + " ".join(parts) + " }"}, {"Authorization": "bearer " + token})
        for n, full in enumerate(batch):
            node = (res.get("data") or {}).get(f"r{n}")
            if node:
                found[full] = node["stargazerCount"]
        time.sleep(1.5)  # GitHub limits bursts of GraphQL queries
    print(f"GitHub: {len(found):,} of {len(repos):,} repositories")
    return found


# ---------------------------------------------------------------- the words around the figures

def long_date(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def short_date(d):
    return f"{d.day} {MONTHS[d.month - 1][:3]} {d.year}"


def sub(text, pattern, repl, what):
    """Replace exactly one occurrence, or stop: a sentence that no longer matches must be looked at by a person."""
    new, n = re.subn(pattern, lambda m: repl, text)
    if n != 1:
        raise RuntimeError(f"expected one '{what}' sentence, found {n}")
    return new


def retext(meta, readme, asof, through, papers):
    """Move the stated dates and the counts that follow from the data."""
    n = len(papers)
    pct = lambda k: round(100 * k / n)
    coded = sum(bool(p.get("h")) for p in papers)
    placed = sum(bool(p.get("o")) for p in papers)
    untagged = sum(not p.get("g") for p in papers)
    day = r"\d{1,2} [A-Z][a-z]+ 202[67]"
    meta["sub"] = sub(meta["sub"], rf"^[\d,]+ robot-learning papers first submitted to arXiv from 1 January to (?:{day})",
                      f"{n:,} robot-learning papers first submitted to arXiv from 1 January to {long_date(through)}", "summary")
    note = meta["note"]
    note = sub(note, rf"counted to (?:{day}) \(minimum one day\)", f"counted to {long_date(asof)} (minimum one day)", "citation rate date")
    note = sub(note, rf"\(hover a count to see both\), retrieved (?:{day})", f"(hover a count to see both), retrieved {long_date(asof)}", "citations date")
    note = sub(note, rf"GitHub stars were counted on (?:{day})", f"GitHub stars were counted on {short_date(asof)}", "stars date")
    note = sub(note, r"; [\d,]+ papers \(\d+%\) link one\.", f"; {coded:,} papers ({pct(coded)}%) link one.", "papers with code")
    note = sub(note, r"Affiliation found for [\d,]+ of [\d,]+ papers \(\d+%\)\.", f"Affiliation found for {placed:,} of {n:,} papers ({pct(placed)}%).", "affiliations found")
    topics = re.search(r"fit none of the (\d+)\.", note).group(1)
    note = sub(note, r"and [\d,]+ papers \(\d+%\) fit none of the \d+\.", f"and {untagged:,} papers ({pct(untagged)}%) fit none of the {topics}.", "untagged papers")
    meta["note"] = note
    meta["asof"], meta["through"] = asof.isoformat(), through.isoformat()
    readme = sub(readme, rf"\| Papers \| [\d,]+ arXiv papers first submitted 1 Jan – (?:{day})", f"| Papers | {n:,} arXiv papers first submitted 1 Jan – {short_date(through)}", "README papers")
    readme = sub(readme, r"[\d,]+ papers \(\d+%\) fit none of the \d+ and appear", f"{untagged:,} papers ({pct(untagged)}%) fit none of the {topics} and appear", "README untagged")
    readme = sub(readme, rf"OpenAlex counts, retrieved (?:{day})", f"OpenAlex counts, retrieved {short_date(asof)}", "README citations date")
    readme = sub(readme, rf"arXiv version, counted to (?:{day})", f"arXiv version, counted to {short_date(asof)}", "README rate date")
    readme = sub(readme, rf"links as its code, counted (?:{day})", f"links as its code, counted {short_date(asof)}", "README stars date")
    readme = sub(readme, r"[\d,]+ papers \(\d+%\) link one; the others", f"{coded:,} papers ({pct(coded)}%) link one; the others", "README papers with code")
    return readme


def dump(data):
    """The file's own layout: one record per line."""
    records = ",\n".join(json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in data["papers"])
    return '{"meta":' + json.dumps(data["meta"], ensure_ascii=False) + ',\n"papers":[\n' + records + '\n]}\n'


def apply(data, readme, asof, through, added, oa, orgs, s2, stars):
    """Put the new papers and the fetched figures on the data. Returns the new README text and a summary."""
    count_before = len(data["papers"])
    before = sum(p["c"] for p in data["papers"])
    stars_before = sum(p.get("s") or 0 for p in data["papers"] if p.get("h"))
    merge(data, added)
    papers = data["papers"]
    for p in papers:
        if p["i"] in oa:
            p["co"] = oa[p["i"]]
        if p["i"] in s2:
            p["cs"] = s2[p["i"]]
        p["c"] = max(p.get("cs") or 0, p.get("co") or 0)
        if p.get("h") and p["h"] in stars:
            p["s"] = stars[p["h"]]
        if not p.get("o") and p["i"] in orgs:
            p["o"], p["cc"], p["os"] = orgs[p["i"]][0], orgs[p["i"]][1], "p"
    after = sum(p["c"] for p in papers)
    stars_after = sum(p.get("s") or 0 for p in papers if p.get("h"))
    if after < before * 0.98 or stars_after < stars_before * 0.9:
        raise RuntimeError(f"totals fell too far to be believed: citations {before:,} -> {after:,}, stars {stars_before:,} -> {stars_after:,}")
    readme = retext(data["meta"], readme, asof, through, papers)
    new = len(papers) - count_before
    return readme, new, f"{new:,} new papers ({len(papers):,} in all); citations {before:,} -> {after:,}; stars {stars_before:,} -> {stars_after:,}"


def save_ids(known):
    IDS.parent.mkdir(parents=True, exist_ok=True)
    IDS.write_text(json.dumps(dict(sorted(known.items())), indent=0) + "\n", encoding="utf-8")


def git(*args, check=True):
    return subprocess.run(["git", "-C", str(ROOT), *args], check=check, capture_output=True, text=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="write papers.json and README.md here, do not commit or push")
    parser.add_argument("--today", help="pretend today is this date (YYYY-MM-DD), for testing the cut-off")
    parser.add_argument("--papers-only", action="store_true", help="step 1 only: add papers, leave the figures as they are")
    parser.add_argument("--list", type=Path, help="also write the added papers to this tab-separated file")
    parser.add_argument("--title-searches", type=int, default=300, help="most OpenAlex title searches in one run (each costs ten lookups)")
    args = parser.parse_args()
    today = datetime.date.fromisoformat(args.today) if args.today else datetime.datetime.now(datetime.timezone.utc).date()
    if today > LAST_RUN:
        print(f"The leaderboard covers {YEAR} and closed on {long_date(LAST_RUN)}: nothing to update.")
        return
    data = json.loads(DATA.read_text(encoding="utf-8"))

    added, through = new_papers(data, today)
    through = max(through, datetime.date.fromisoformat(data["meta"].get("through") or data["meta"]["asof"]))
    if args.list:
        args.list.write_text("arxiv\tdate\ttopics\ttitle\n" + "".join(f"{p['i']}\t{p['d']}\t{', '.join(p['g'])}\t{p['t']}\n" for p in sorted(added, key=lambda p: p["d"])))
    everything = data["papers"] + added

    oa, orgs, s2, stars = {}, {}, {}, {}
    known = json.loads(IDS.read_text(encoding="utf-8")) if IDS.exists() else {}
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not args.papers_only:
        oa, orgs = openalex(everything, os.environ.get("OPENALEX_API_KEY", "").strip(), known, args.title_searches)
        key = os.environ.get("S2_API_KEY", "").strip()
        try:
            s2 = semantic_scholar(everything, key)
        except RuntimeError as e:
            # a key the service refuses must not leave us with less than no key at all: fall back to the anonymous lookup.
            # OpenAlex alone still gives every paper a current count; Semantic Scholar keeps its last known ones
            print("Semantic Scholar: the lookup with the key failed:", str(e)[:160])
            try:
                s2, key = semantic_scholar(everything, ""), ""
            except RuntimeError:
                s2, key = {}, ""
        try:
            stars = github_stars(everything, token) if token else {}
        except RuntimeError as e:
            # stars are the least of the figures: without them today, the rest still goes out and stars keep yesterday's count
            print("GitHub: no stars today:", str(e)[:160])
            stars, token_ok = {}, False
        else:
            token_ok = bool(token)
        with_oa = sum(p.get("co") is not None for p in data["papers"])
        with_repo = len({p["h"] for p in everything if p.get("h")})
        if len(oa) < 0.75 * with_oa or (key and len(s2) < 0.9 * sum(p.get("cs") is not None for p in data["papers"])) or (token_ok and len(stars) < 0.9 * with_repo):
            sys.exit("a source returned far less than it should have: nothing written")
    asof = datetime.date.fromisoformat(data["meta"]["asof"]) if args.papers_only else today

    if args.dry_run:
        readme, new, summary = apply(data, README.read_text(encoding="utf-8"), asof, through, added, oa, orgs, s2, stars)
        DATA.write_text(dump(data), encoding="utf-8")
        README.write_text(readme, encoding="utf-8")
        save_ids(known)
        print("dry run:", summary)
        moved = sorted((p for p in data["papers"] if p["i"] in oa), key=lambda p: -p["c"])[:10]
        print("  top 10 by citations now:", [(p["i"], p["c"], p.get("cs"), p.get("co")) for p in moved])
        return
    # Put everything on the branch as it is now, so a vote tally or a hand edit made meanwhile is kept
    for attempt in range(3):
        git("fetch", "-q", "origin", BRANCH)
        git("reset", "-q", "--hard", f"origin/{BRANCH}")
        data = json.loads(DATA.read_text(encoding="utf-8"))
        readme, new, summary = apply(data, README.read_text(encoding="utf-8"), asof, through, added, oa, orgs, s2, stars)
        DATA.write_text(dump(data), encoding="utf-8")
        README.write_text(readme, encoding="utf-8")
        save_ids(known)
        if not git("status", "--porcelain").stdout.strip():
            print("nothing changed")
            return
        git("add", "papers.json", "README.md", str(IDS.relative_to(ROOT)))
        git("-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit", "-q", "-m", f"Update data: {short_date(asof)}" + (f", {new} new paper{'' if new == 1 else 's'}" if new else ""), "-m", summary)
        if git("push", "-q", "origin", f"HEAD:{BRANCH}", check=False).returncode == 0:
            print("saved:", summary)
            # publish now rather than waiting for the next site build
            try:
                request(f"https://api.github.com/repos/{REPO}/pages/builds", {}, {"Authorization": "bearer " + token, "Accept": "application/vnd.github+json"}, tries=2)
            except Exception as e:
                print("could not request a Pages build:", e)
            return
        time.sleep(5)
    sys.exit("could not push the updated data")


if __name__ == "__main__":
    main()
