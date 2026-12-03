"""Builds tasks.json and board.json for the Sprint 9 dashboard from the Scrum board snapshot."""
import io, json, subprocess, datetime, os

SP = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(SP, "site")
os.makedirs(OUT, exist_ok=True)
s9 = json.load(io.open(os.path.join(SP, "s9.json"), encoding="utf-8"))
s9 = {int(k): v for k, v in s9.items()}

TEAM = {
    "Dimspronos": "Offline mode and end-to-end tests",
    "luigiIeracitano": "First screens, documentation and team screens",
    "Lvuilleum": "Moderation and event covers",
    "nestama4real": "Chat and membership",
    "sefaav": "Account deletion and privacy",
    "thibaudPn": "Event deletion and forms",
    "yuaelTek": "Event day, the map and the Sonar gate",
}
NAME = {"Dimspronos": "Mattia", "luigiIeracitano": "Luigi", "Lvuilleum": "Liam",
        "nestama4real": "Nestor", "sefaav": "Sefa", "thibaudPn": "Thibaud (PO)",
        "yuaelTek": "Yuael"}

# Ranked unassigned tasks: rank -> (issue, tier, why)
RANKED = [
    (925, "A", "Coaches' row 4, and M3 Functionality: an organizer can assign a volunteer outside every shift they chose. Waits only on #825, 1 h on day one."),
    (296, "A", "Coaches' row 18: a rejected application just disappears. P0, and the volunteer side of #200."),
    (739, "A", "Coaches' row 5: My events loads once, so an accepted volunteer still reads \"pending\"."),
    (928, "A", "Coaches' row 7: People loads once. The last one-shot screen of a family already done elsewhere, so the shape is settled."),
    (747, "A", "Coaches' row 2: the forms still show raw coordinates. #746 is merged, so it is unblocked."),
    (200, "A", "Coaches' row 17: a rejection is final. P0, and what #296 reports to the volunteer."),
    (823, "A", "M3 offline: an announcement sent offline is never posted. Needs the stand-up decision in the issue."),
    (337, "B", "A volunteer who left an event still reads its missions and check-ins: M3 Functionality blue, no information disclosure."),
    (753, "B", "The rules check nothing of the organizer's assignments: an over-full or closed mission can still be assigned."),
    (784, "B", "Accepting a schedule can book someone twice when a manager assigns by hand in the same window."),
    (850, "B", "Sharing says \"no location access\" when only the approximate location was granted."),
    (474, "B", "Candidates can read every team's members through the event's teams."),
    (930, "C", "Coaches' row 9: the empty-state cards are not a tutorial. The largest new feature on the list."),
    (907, "C", "Three different mission cards for three roles: M3 User experience asks for visual consistency."),
    (765, "C", "The join code has three names across the screens. 30 minutes."),
    (595, "C", "Organizers are not notified of a new application."),
    (915, "C", "The pull to refresh does not match the floating bars."),
    (894, "D", "Unblocks #893, #895 and #914: the floating top bar the three of them build on."),
    (914, "D", "Swipe between an event's tabs. Needs #894."),
    (916, "D", "Swipe from an event back to My events. Needs #914."),
    (895, "D", "Switch events from the top bar title. Needs #894 and #914."),
    (893, "D", "Run the map behind the top bar. Needs #894."),
    (920, "D", "Firebase Storage for the event covers: the only backend piece of that story."),
    (921, "D", "Choose a cover photo. Needs #919 (Liam) and #920."),
    (922, "D", "Show the organizer's photo on the covers. Needs #918 (Liam)."),
    (923, "D", "Delete a cover when its event or its organizer's account goes. Needs #920 and #921."),
    (873, "D", "The map redesign itself: a tracking issue, its work is the sub-issues below."),
    (875, "D", "Redesign the mission pins. Unblocks #876."),
    (877, "D", "Raise a mission card on tap. Unblocks #878, #879, #880 and #886."),
    (884, "D", "Show each role its missions."),
    (885, "D", "Filter the map by role."),
    (889, "D", "Share the organizer's position. Unblocks #883."),
    (876, "D", "Merge the missions sharing a place. Needs #875."),
    (878, "D", "Swipe between missions in the card. Needs #877."),
    (879, "D", "Open the route to a mission. Needs #877."),
    (880, "D", "Fold the mission card. Needs #877."),
    (886, "D", "Open a person's card. Needs #877. Unblocks #887."),
    (887, "D", "Contact a person from the map. Needs #886."),
    (882, "D", "Show a volunteer their team and manager. Needs #901 and #902 (both assigned)."),
    (883, "D", "Show a manager the staff. Needs #901, #889 and #902."),
]
TIERS = {
    "A": "Pull in first — mandatory M3 work and the coaches' feedback",
    "B": "Correctness, security and reliability",
    "C": "User experience and consistency",
    "D": "Design families — cosmetic, large, and mostly waiting on each other",
}

# every blocker referenced, inside the sprint or not
blockers = set()
for v in s9.values():
    blockers.update(v["blockedBy"])
outside = sorted(b for b in blockers if b not in s9)


def state_of(numbers):
    """state of each issue number, from the GitHub API"""
    out = {}
    for i in range(0, len(numbers), 25):
        chunk = numbers[i : i + 25]
        q = ("{ repository(owner:\"Shifter-Swent\",name:\"shifter\"){ "
             + " ".join("n%d: issue(number:%d){ number state }" % (n, n) for n in chunk)
             + " } }")
        r = subprocess.run(["gh", "api", "graphql", "-f", "query=" + q],
                           capture_output=True, text=True, encoding="utf-8")
        for v in (json.loads(r.stdout).get("data", {}).get("repository") or {}).values():
            if v:
                out[v["number"]] = v["state"]
    return out


states = state_of(sorted(s9) + outside)
ranks = {n: i + 1 for i, (n, _, _) in enumerate(RANKED)}
assert set(ranks) == {n for n, v in s9.items() if not v["who"]}, "ranking must cover every unassigned task"

tasks = {}
for n, v in sorted(s9.items()):
    tasks[str(n)] = {
        "n": n, "title": v["title"], "who": v["who"], "est": v["est"], "prio": v["prio"],
        "epic": v["epic"], "kind": v["tt"], "labels": v["labels"], "parent": v["parent"],
        "blockedBy": sorted(v["blockedBy"]), "blocking": sorted(v["blocking"]),
        "rank": ranks.get(n), "why": next((w for m, _, w in RANKED if m == n), None),
        "tier": next((t for m, t, _ in RANKED if m == n), None),
    }

people = []
for login, team in sorted(TEAM.items(), key=lambda kv: kv[0].lower()):
    mine = sorted(n for n, v in s9.items() if login in v["who"])
    people.append({"login": login, "name": NAME[login], "team": team, "issues": mine,
                   "minutes": sum(s9[n]["est"] or 0 for n in mine)})

now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
json.dump({"sprint": 9, "repo": "Shifter-Swent/shifter", "project": 2, "builtAt": now,
           "tiers": TIERS, "people": people, "tasks": tasks,
           "outsideBlockers": {str(b): states.get(b, "OPEN") for b in outside}},
          io.open(os.path.join(OUT, "tasks.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

items = {}
for n in sorted(s9):
    items[str(n)] = {"status": "Sprint Backlog", "issue": states.get(n, "OPEN")}
for b in outside:
    items[str(b)] = {"status": None, "issue": states.get(b, "OPEN")}
json.dump({"syncedAt": now, "source": "Scrum Board", "items": items},
          io.open(os.path.join(OUT, "board.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

print("tasks:", len(tasks), "people:", len(people), "ranked:", len(RANKED))
print("outside blockers:", {b: states.get(b) for b in outside})
print("total minutes:", sum(v["est"] or 0 for v in s9.values()))
for p in sorted(people, key=lambda x: -x["minutes"]):
    print("  %-17s %4d min  %.1f h  %s" % (p["login"], p["minutes"], p["minutes"] / 60, p["team"]))
