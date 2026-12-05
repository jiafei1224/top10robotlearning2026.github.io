"""Count the votes for the top paper of 2026 and write votes.json.

A vote is an issue labeled "vote" (the vote issue form adds the label) that names a paper on the leaderboard by its
arXiv id. Each GitHub account has one vote: its latest. Issues labeled "invalid" are not counted, so the site's owner
can strike a vote. Every open vote issue gets a reply saying what was recorded, and is then closed.

Every run recounts all vote issues, so a failed or skipped run is put right by the next one.
Runs in GitHub Actions from the repository root, with GITHUB_TOKEN, GITHUB_REPOSITORY and GITHUB_REF_NAME set.
Issue text is only matched against arXiv ids: it is never run, and never passed to a shell."""
import datetime
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from collections import Counter

REPO = os.environ["GITHUB_REPOSITORY"]
TOKEN = os.environ["GITHUB_TOKEN"]
BRANCH = os.environ.get("GITHUB_REF_NAME") or "main"
SITE = "https://jiafei1224.github.io/top10robotlearning2026.github.io/"
API = "https://api.github.com"
ARXIV = re.compile(r"(?<![\d.])(\d{4}\.\d{4,5})(?:v\d+)?(?!\d)")


def gh(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(5):
        req = urllib.request.Request(API + path, data=data, method=method, headers={
            "Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "top10-vote-tally"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            if e.code >= 500 or (e.code in (403, 429) and e.headers.get("Retry-After")):
                time.sleep(int(e.headers.get("Retry-After") or 5 * (attempt + 1)))
                continue
            raise
        except urllib.error.URLError:
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"{method} {path}: GitHub kept failing")


def git(*args, check=True):
    return subprocess.run(["git", *args], check=check, capture_output=True, text=True)


papers = {p["i"]: p["t"] for p in json.load(open("papers.json", encoding="utf-8"))["papers"]}

issues, page = [], 1
while True:
    batch = gh("GET", f"/repos/{REPO}/issues?labels=vote&state=all&sort=created&direction=asc&per_page=100&page={page}")
    issues += [i for i in batch if "pull_request" not in i]
    if len(batch) < 100:
        break
    page += 1


def named_paper(issue):
    """The arXiv id an issue votes for, or None and a cleaned-up copy of what it said instead."""
    body = issue.get("body") or ""
    m = re.search(r"###\s*arXiv ID\s*\n+([^\n]*)", body)
    answer = (m.group(1) if m else body).strip()
    ids = ARXIV.findall(answer) or ARXIV.findall(issue.get("title") or "")
    for i in ids:
        if i in papers:
            return i, None
    said = ids[0] if ids else re.sub(r"[^\w.\-/: ]", "", answer)[:40].strip()
    return None, said or "an empty answer"


# oldest first, so each account's last vote wins
ballot = {}     # account -> issue number of its counted vote
vote_of = {}    # issue number -> arXiv id
before = {}     # issue number -> the arXiv id the same account had voted for until then
problems = {}   # issue number -> what it named instead of a paper on the leaderboard
skipped = set() # labeled invalid, or opened by a bot or a deleted account
for it in sorted(issues, key=lambda i: (i["created_at"], i["number"])):
    n, user = it["number"], it.get("user") or {}
    login = (user.get("login") or "").lower()
    labels = {lab["name"].lower() for lab in it.get("labels") or []}
    if "invalid" in labels or not login or login == "ghost" or user.get("type") == "Bot":
        skipped.add(n)
        continue
    pid, said = named_paper(it)
    if not pid:
        problems[n] = said
        continue
    if login in ballot:
        before[n] = vote_of[ballot[login]]
    ballot[login] = n
    vote_of[n] = pid
tally = Counter(vote_of[n] for n in ballot.values())
new = {"voters": len(ballot), "votes": dict(sorted(tally.items(), key=lambda kv: (-kv[1], kv[0])))}
print(f"vote issues: {len(issues)} | voters: {len(ballot)} | papers with votes: {len(tally)} | "
      f"not a paper on the leaderboard: {len(problems)} | not counted (invalid, bots): {len(skipped)}")


def save():
    """Commit votes.json if the tally changed. Starts from the branch as it is now, so it never conflicts."""
    for attempt in range(3):
        git("fetch", "-q", "origin", BRANCH)
        git("reset", "-q", "--hard", f"origin/{BRANCH}")
        try:
            old = json.load(open("votes.json", encoding="utf-8"))
        except (OSError, ValueError):
            old = {}
        if {"voters": old.get("voters"), "votes": old.get("votes")} == new:
            print("tally unchanged")
            return False
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open("votes.json", "w", encoding="utf-8") as fh:
            json.dump({"updated": now, **new}, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        git("add", "votes.json")
        git("-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit", "-q", "-m", f"Vote tally: {new['voters']} voter{'' if new['voters'] == 1 else 's'}")
        if git("push", "-q", "origin", f"HEAD:{BRANCH}", check=False).returncode == 0:
            print("tally saved")
            return True
        time.sleep(5)
    raise RuntimeError("could not push votes.json")


if save():
    # publish the new votes.json now rather than waiting for the next site build
    try:
        gh("POST", f"/repos/{REPO}/pages/builds")
    except Exception as e:
        print("could not request a Pages build:", e)

# reply to and close every open vote issue
for it in issues:
    if it["state"] != "open":
        continue
    n = it["number"]
    login = (it.get("user") or {}).get("login") or ""
    if n in skipped:
        gh("PATCH", f"/repos/{REPO}/issues/{n}", {"state": "closed", "state_reason": "not_planned"})
        continue
    if n in problems:
        msg = (f"Sorry @{login}, `{problems[n]}` is not a paper on the leaderboard, so no vote was recorded. "
               f"Find your paper on the [leaderboard]({SITE}) and use its **Vote** button, which fills in its arXiv ID.")
        reason = "not_planned"
    elif ballot.get(login.lower()) == n:
        pid = vote_of[n]
        msg = f"Thanks @{login}! Your vote for **{papers[pid]}** ([arXiv {pid}](https://arxiv.org/abs/{pid})) is recorded."
        if before.get(n) and before[n] != pid:
            msg += f" It replaces your earlier vote for **{papers[before[n]]}**."
        msg += (f"\n\nThe [leaderboard]({SITE}) shows the new tally within a few minutes (rank the Top 10 by **Votes**). "
                "To change your vote, vote for another paper: only your latest vote counts.")
        reason = "completed"
    else:
        latest = ballot[login.lower()]
        msg = (f"Thanks @{login}. Your later vote, #{latest} for **{papers[vote_of[latest]]}**, is the one that counts, "
               "so this one was not added.")
        reason = "not_planned"
    gh("POST", f"/repos/{REPO}/issues/{n}/comments", {"body": msg})
    gh("PATCH", f"/repos/{REPO}/issues/{n}", {"state": "closed", "state_reason": reason})
    print(f"replied to #{n} ({reason})")
