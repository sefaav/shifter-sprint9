#!/usr/bin/env python3
"""Writes board.json from the Scrum board. Run by .github/workflows/board.yml, never in a browser.

Reads the token from GH_TOKEN (a repository secret in CI). The token never reaches the published
site: only board.json does, and it holds nothing but what the issues already say in public.
"""
import json, os, re, sys, urllib.request, datetime

REPO_OWNER, REPO_NAME = "Shifter-Swent", "shifter"
PROJECT_ID = "PVT_kwDOFAHJ_s4BlKtC"
HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN = os.environ.get("GH_TOKEN") or ""

FRAGMENT = """
fragment F on Issue { number state
  assignees(first: 3) { nodes { login } }
  blockedBy(first: 20) { nodes { number } }
  projectItems(first: 10) { nodes { project { id }
    status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
    priority: fieldValueByName(name: "Priority") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
    est: fieldValueByName(name: "Estimated Time") { ... on ProjectV2ItemFieldNumberValue { number } } } }
  closedByPullRequestsReferences(first: 5, includeClosedPrs: true) { nodes { number state } } }
"""


def numbers_from_index():
    """The issue numbers the page shows, so the snapshot covers exactly them."""
    html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
    return sorted({int(n) for n in re.findall(r"\{ n: (\d+),", html)})


def graphql(query):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": "bearer " + TOKEN, "Content-Type": "application/json",
                 "User-Agent": "shifter-sprint9-board-sync"})
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)
    if "errors" in out:
        sys.exit("GraphQL: " + json.dumps(out["errors"])[:400])
    return out["data"]["repository"]


def state_of(status, issue, prs):
    """Exactly the rule index.html applies, so a snapshot and a live read agree."""
    s = (status or "").lower()
    if issue == "CLOSED" or s.startswith("done") or any(p["state"] == "MERGED" for p in prs):
        return "done"
    if s == "in review":
        return "review"
    if s == "in development":
        return "dev"
    if any(p["state"] == "OPEN" for p in prs):
        return "review"
    return "todo"


def main():
    if not TOKEN:
        sys.exit("GH_TOKEN is not set: this script only runs in CI, with the repository secret.")
    numbers = numbers_from_index()
    items = {}
    for i in range(0, len(numbers), 40):
        chunk = numbers[i:i + 40]
        body = " ".join("i%d: issue(number:%d) { ...F }" % (n, n) for n in chunk)
        repo = graphql('query { repository(owner:"%s", name:"%s") { %s } }%s'
                       % (REPO_OWNER, REPO_NAME, body, FRAGMENT))
        for n in chunk:
            issue = repo.get("i%d" % n)
            if not issue:
                continue
            item = next((x for x in issue["projectItems"]["nodes"]
                         if x and x.get("project", {}).get("id") == PROJECT_ID), None) or {}
            status = ((item.get("status") or {}).get("name")) or ""
            prio = ((item.get("priority") or {}).get("name")) or ""
            est = ((item.get("est") or {}).get("number"))
            prs = [{"n": p["number"], "state": p["state"]}
                   for p in issue["closedByPullRequestsReferences"]["nodes"] if p]
            items[str(n)] = {
                "status": status, "prio": prio, "issue": issue["state"], "prs": prs,
                "state": state_of(status, issue["state"], prs),
                "who": (issue["assignees"]["nodes"][0]["login"] if issue["assignees"]["nodes"] else ""),
                "est": int(est) if est else 0,
                "deps": sorted(d["number"] for d in issue["blockedBy"]["nodes"]),
            }
    if not any(v["status"] for v in items.values()):
        sys.exit("No project field came back: the token is missing the project scope.")
    path = os.path.join(HERE, "board.json")
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    try:
        before = json.load(open(path, encoding="utf-8"))
    except Exception:
        before = {}
    # Only a real change rewrites the file: the commit, and the Pages rebuild behind it, are for
    # news and not for a new timestamp. syncedAt therefore says when the board last moved.
    if before.get("items") == items:
        print("board unchanged since %s: nothing to commit" % before.get("syncedAt"))
        return
    out = {"syncedAt": now, "source": "Scrum Board", "items": items}
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=False)
    open(path, "a", encoding="utf-8").write(chr(10))
    moved = [n for n, v in items.items() if before.get("items", {}).get(n) != v]
    print("board.json: %d issues, %d done, %d changed: %s"
          % (len(items), sum(1 for v in items.values() if v["state"] == "done"),
             len(moved), ", ".join("#" + n for n in moved[:12])))


if __name__ == "__main__":
    main()
