"""Keep a set of Apple Reminders lists and the vault in step.

The lists are yours: you write and tick them by hand, on the phone or the Mac, and they work
with this script, Claude and GitHub all off.

    Inbox      quick notes, unsorted, until the next digest
    Routine    repeats on set days of the week
    Tasks      one-off, with a date or without. areas.json can split it: see AREAS below
    Read       saved to read

While the Mac is awake, the sync:

- adds every open loop to Tasks, or its area, or Read if its category is reading, with its priority. The
  note under it begins "Added by AI". A loop set to someday is parked: it stays in the vault.
- leaves an item you wrote, or moved by hand, where you put it.
- closes a loop when you tick its reminder, and reopens it when you untick it.
- follows a date or a priority you change in Reminders.
- saves a copy of the lists to lists/to-do.md in the vault, for the brief and /deep-check.

**It never changes, ticks or removes a reminder by itself.** Whatever would do so, such as a
date that moved in the vault, becomes a question. A session asks it and passes on the answer:

    python scripts/reminders_sync.py --questions
    python scripts/reminders_sync.py --approve move:2026-09-01-cv-update:2026-09-20
    python scripts/reminders_sync.py --decline move:2026-09-01-cv-update:2026-09-20

A session adds an item with --add, which refuses a title already open on any list but the Inbox:

    python scripts/reminders_sync.py --add "Call the bank" --due 2027-01-08 --note "Before noon."
    python scripts/reminders_sync.py --add "Maths" --repeat mon,thu --until 2027-02-05

The Inbox is the user's to fill and nothing leaves it by itself. /deep-check reads it with them,
then settles each note as they answered, by the key --inbox prints beside it:

    python scripts/reminders_sync.py --inbox
    python scripts/reminders_sync.py --settle 1A2B3C4D=tasks:2027-01-08 5E6F7A8B=read 9C0D1E2F=drop

tasks, read or the name of an area moves the note to that list, with a date if one is given. done ticks it, for one
written into the vault or added as a routine. drop removes it.

Only the lists named by BRAIN_REMINDERS_LISTS, "Inbox,Routine,Tasks,Read" unless set, are ever
read. No model is involved. The script works in its own copy of the vault, in
~/Library/Application Support/loose-ends, so it cannot collide with a session's edits, and it
saves to the vault the way the GitHub jobs do, by commit and push. Without --push it changes
nothing there.

    python scripts/reminders_sync.py --dry-run           # say what a sync would do
    python scripts/reminders_sync.py --install --push    # every 30 minutes, from launchd
    python scripts/reminders_sync.py --uninstall

macOS only. Stdlib only, like telegram_checklist.py, whose loop-writing functions it uses.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import plistlib
import re
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = Path(os.environ.get("BRAIN_SYNC_HOME",
                           Path.home() / "Library" / "Application Support" / "loose-ends"))
COPY = HOME / "vault"
STATE = HOME / "reminders.json"
LOG = HOME / "reminders.log"
LISTS = os.environ.get("BRAIN_REMINDERS_LISTS", "Inbox,Routine,Tasks,Read").split(",")
INBOX, ROUTINE, TASKS, READ = LISTS

# Tasks can be split into areas of life, in areas.json beside the state file. It is kept out of
# the repository, since what someone files their life under is theirs:
#
#   {"areas": ["School", "Projects", "Wishlist"],     the lists, in place of Tasks
#    "default": "Projects",                           for a category not named below
#    "categories": {"education": "School", "purchases": "Wishlist"},
#    "quiet": ["Wishlist"],                           kept out of the emails
#    "dated": {"Wishlist": "Projects"}}               where one with a date goes instead
AREAS = {"areas": [TASKS], "default": TASKS, "categories": {}, "quiet": [], "dated": {}}
AREAS_FILE = HOME / "areas.json"
if AREAS_FILE.is_file():
    AREAS.update(json.loads(AREAS_FILE.read_text(encoding="utf-8")))
    LISTS = [INBOX, ROUTINE, *AREAS["areas"], READ]
# Where parked loops were kept until January 2027. Read while it is there, and never made.
PARKED = "Someday"

# telegram_checklist reads this when imported, so it is set first: the copy, never the vault a
# session may be editing.
os.environ["BRAIN_VAULT"] = str(COPY)
sys.path.insert(0, str(ROOT / "scripts"))
import telegram_checklist as tc  # noqa: E402
from telegram_capture import looks_like_secret  # noqa: E402

LABEL = "com.loose-ends.reminders"
AGENT = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
EVERY = 30 * 60

SNAPSHOT = "lists/to-do.md"
# Done items stay in the copy this long. They stay in Reminders until you clear them.
KEEP_DONE = timedelta(days=30)
# When the phone alerts. The same hours as the reminder emails.
ALERT = {"morning": "07:00", "evening": "19:30"}

RANKS = ("high", "medium", "low")

WEEKDAYS = ("sun", "mon", "tue", "wed", "thu", "fri", "sat")  # 1 to 7, as EventKit counts

BY_AI = "Added by AI"
TICK_NOTE = "Ticked in Reminders."


class Stop(Exception):
    """Something that ends this run with nothing half done. The next run starts afresh."""


# --- Reminders ----------------------------------------------------------------------------


def bridge(op: str, **args) -> dict:
    """Run one operation in Reminders, on those lists alone."""
    try:
        r = subprocess.run(["osascript", "-l", "JavaScript", str(ROOT / "scripts" / "reminders.js"),
                            json.dumps({"op": op, "lists": LISTS, **args})],
                           capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        raise Stop("Reminders did not answer in two minutes. If macOS is asking whether to allow "
                   "control of Reminders, click Allow.") from None
    if r.returncode:
        err = r.stderr.strip()
        if "-1743" in err:
            raise Stop("macOS refused access. System Settings > Privacy & Security > Automation: "
                       "turn on Reminders.")
        raise Stop(f"Reminders: {err}")
    out = json.loads(r.stdout)
    if out.get("error") == "no-list":
        raise Stop(f'There is no list called "{out["list"]}" in Reminders. Rename it back, or '
                   f"take it out of \"lists\" in {STATE} to have it made again.")
    if out.get("error"):
        raise Stop(out["error"])
    return out


# --- the vault's copy ---------------------------------------------------------------------


def git(*args: str, ok: bool = False) -> subprocess.CompletedProcess:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    r = subprocess.run(["git", "-C", str(COPY), *args], capture_output=True, text=True, env=env,
                       timeout=120)
    if r.returncode and not ok:
        raise Stop(f"git {args[0]}: {r.stderr.strip()[:300]}")
    return r


def refresh() -> None:
    """The vault as it stands on GitHub. Nothing is kept in the copy between runs."""
    if not (COPY / ".git").is_dir():
        url = subprocess.run(["git", "-C", str(ROOT / "vault"), "remote", "get-url", "origin"],
                             capture_output=True, text=True).stdout.strip()
        if not url:
            raise Stop("The vault has no GitHub remote to sync with.")
        COPY.mkdir(parents=True, exist_ok=True)
        git("init", "-q", "-b", "main")
        git("remote", "add", "origin", url)
    git("fetch", "-q", "origin", "main")
    git("reset", "-q", "--hard", "origin/main")
    git("clean", "-fdq")


def save(message: str) -> bool:
    """Commit and push. False when someone else pushed first, so the run starts again."""
    git("add", *(p for p in ("lists", "loops", "log.md") if (COPY / p).exists()))
    if git("diff", "--cached", "--quiet", ok=True).returncode == 0:
        return True
    git("-c", "user.name=Reminders sync", "-c", "user.email=reminders-sync@localhost",
        "commit", "-q", "-m", message)
    return git("push", "-q", "origin", "HEAD:main", ok=True).returncode == 0


def last_section(text: str) -> str:
    return text[text.rfind("\n## "):] if "\n## " in text else ""


def read_loops() -> dict[str, dict]:
    out = {}
    for folder in (tc.CLOSED, tc.OPEN):
        for p in (COPY / folder).glob("*.md"):
            text = p.read_text(encoding="utf-8", errors="replace")
            due = tc.field(text, "due")
            out[p.stem] = {
                "open": folder == tc.OPEN, "status": tc.field(text, "status"),
                "title": tc.field(text, "title") or p.stem, "summary": tc.field(text, "summary"),
                "category": tc.field(text, "category"),
                "due": due if re.fullmatch(r"\d{4}-\d{2}-\d{2}", due) else None,
                "nudge": tc.field(text, "nudge") or "morning",
                "priority": rank if (rank := tc.field(text, "priority")) in RANKS else "",
                "ticked": folder == tc.CLOSED and TICK_NOTE in last_section(text),
            }
    return out


def write_loop(kind: str, stem: str, due: str | None, today: date) -> str:
    """Apply one change you made in Reminders, or approved. Returns a line for the log.

    `due` is the new date of a move, or the new priority of a rank.
    """
    op, cl = COPY / tc.OPEN / f"{stem}.md", COPY / tc.CLOSED / f"{stem}.md"
    day = today.isoformat()
    title, _ = tc.facts(cl if kind == "reopen" else op, stem)
    if kind == "done":
        tc.move(op, cl, {"status": "done", "folder": tc.CLOSED, "updated": day},
                f"## Done — {day}\n\n{TICK_NOTE}")
        tc.append_log(f"## [{day}] close | {title} — done, ticked in Reminders")
        return f"closed: {title}"
    if kind == "drop":
        tc.move(op, cl, {"status": "killed", "folder": tc.CLOSED, "updated": day},
                f"## Killed — {day}\n\nDeleted from Reminders, and dropped here on a yes.")
        tc.append_log(f"## [{day}] close | {title} — dropped, deleted from Reminders")
        return f"dropped: {title}"
    if kind == "reopen":
        tc.move(cl, op, {"status": "open", "folder": tc.OPEN, "updated": day},
                f"## Reopened — {day}\n\nTick undone in Reminders.")
        tc.append_log(f"## [{day}] close | {title} — reopened, tick undone in Reminders")
        return f"reopened: {title}"
    if kind == "rank":
        text = op.read_bytes().decode("utf-8")
        text = (tc.set_fields(text, {"priority": due}) if due
                else re.sub(r"^priority:.*\n", "", text, count=1, flags=re.M))
        op.write_bytes(text.encode("utf-8"))
        tc.append_log(f"## [{day}] loop | {title} — {due or 'no'} priority, set in Reminders")
        return f"priority: {title}, {due or 'none'}"
    raw = op.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    was = tc.field(text, "due") or "no date"
    if due:
        # A date on something set aside takes it up again.
        text = tc.set_fields(text, {"due": due, "status": "open", "updated": day})
        how = f"Moved to {due}, from {was}, in Reminders."
    else:
        text = re.sub(r"^due:.*\n", "", tc.set_fields(text, {"updated": day}), count=1, flags=re.M)
        how = f"Date removed, from {was}, in Reminders."
    text = text.rstrip("\n") + f"\n\n---\n\n## Moved — {day}\n\n{how}\n"
    op.write_bytes(text.replace("\n", nl).encode("utf-8"))
    tc.append_log(f"## [{day}] loop | {title} — {how[0].lower()}{how[1:-1]}")
    return f"date changed: {title}, {was} to {due or 'none'}"


# --- deciding -----------------------------------------------------------------------------


def same(a: str, b: str) -> bool:
    return " ".join(a.split()).casefold() == " ".join(b.split()).casefold()


def said(iso: str | None) -> str:
    if not iso:
        return "no date"
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


def place(loop: dict) -> str:
    """The list a loop belongs on."""
    if loop["category"] == "reading":
        return READ
    area = AREAS["categories"].get(loop["category"], AREAS["default"])
    return AREAS["dated"].get(area, area) if loop["due"] else area


def plan(items: list[dict], loops: dict[str, dict], state: dict) -> dict:
    """What a sync would do. Reads its arguments and changes nothing.

    state["links"] ties a reminder's id to its loop, with the date and priority both had when
    they last agreed. That is what tells a change you made in Reminders, which the vault
    follows, from one made in the vault, which is a question. It also holds the list the
    reminder was last put on, which tells whether you have moved it since.
    """
    by_id = {i["id"]: i for i in items}
    links = {rid: dict(link) for rid, link in state["links"].items()}
    vault, adds, moves, questions = [], [], [], []

    # A reminder you wrote for something the vault also has is tied to it, not added twice.
    tied = {link["loop"] for link in links.values()}
    new = [(s, l) for s, l in loops.items()
           if l["open"] and l["status"] == "open" and s not in tied]
    for stem, loop in sorted(new, key=lambda x: (x[1]["due"] or "9999", x[1]["title"])):
        mine = next((i for i in items if not i["done"] and i["id"] not in links and i["list"] != INBOX
                     and same(i["title"], loop["title"])), None)
        if mine:
            links[mine["id"]] = {"loop": stem, "due": mine["due"], "priority": mine["priority"],
                                 "list": mine["list"], "stay": True}
        else:
            adds.append({"loop": stem, "title": loop["title"], "due": loop["due"],
                         "list": place(loop),
                         "priority": loop["priority"],
                         "time": ALERT.get(loop["nudge"], ALERT["morning"]),
                         "body": f"{BY_AI}, from your vault. {loop['summary']}".strip()})

    # Half the items gone at once is iCloud not having caught up, not you deleting them all.
    live = [r for r, l in links.items() if not l.get("gone")
            and (loop := loops.get(l["loop"])) and loop["open"] and loop["status"] == "open"]
    lost = [r for r in live if r not in by_id]
    if len(lost) >= 3 and len(lost) * 2 >= len(live):
        raise Stop(f"{len(lost)} of {len(live)} linked reminders are missing at once. Nothing was "
                   "changed. If you deleted them, close those loops in a session.")

    def ask(key: str, rid: str, text: str, **do) -> None:
        if key not in state["declined"]:
            questions.append({"key": key, "id": rid, "text": text, **do})

    for rid, link in links.items():
        stem, item, loop = link["loop"], by_id.get(rid), loops.get(link["loop"])
        title = loop["title"] if loop else (item or {}).get("title", stem)
        if item is None:
            link["gone"] = True
            if loop and loop["open"] and loop["status"] == "open":
                ask(f"drop:{stem}", rid, f"You deleted {title} from Reminders. Drop it in the "
                    "vault too?", vault=("drop", stem, None))
            continue
        link.pop("gone", None)
        if item["done"]:
            if loop and loop["open"]:
                vault.append(("done", stem, None))
            link["done"] = True
            continue
        if loop is None:
            ask(f"remove:{stem}", rid, f"{title} is no longer in the vault. Take it off your list?",
                op="remove")
            continue
        if not loop["open"]:
            if link.get("done") and loop["ticked"]:
                vault.append(("reopen", stem, None))
                link["done"] = False
            elif loop["status"] == "done":
                ask(f"tick:{stem}", rid, f"{title} is done in the vault. Tick it in Reminders?",
                    op="complete")
            else:
                ask(f"remove:{stem}", rid, f"{title} was dropped in the vault. Take it off your "
                    "list?", op="remove")
            continue
        link["done"] = False

        theirs, ours, agreed = item["due"], loop["due"], link["due"]
        # A date you put on something parked takes it up again. Otherwise it leaves the phone.
        if loop["status"] != "open" and not (theirs and ours == agreed and theirs != ours):
            ask(f"park:{stem}", rid, f"{title} is parked in the vault. Take it off your phone?",
                op="remove")
            continue
        if theirs == ours:
            link["due"] = ours
        elif ours == agreed and theirs:
            vault.append(("move", stem, theirs))
            link["due"] = theirs
        elif ours == agreed:
            ask(f"undate:{stem}:{ours}", rid, f"You took the date off {title} in Reminders. Take "
                f"{said(ours)} off it in the vault too?", vault=("move", stem, None))
        else:
            ask(f"move:{stem}:{ours or 'none'}", rid, f"{title} has {said(theirs)} in Reminders and "
                f"{said(ours)} in the vault. Change Reminders to {said(ours)}?",
                op="redate", due=ours, time=item["time"] or ALERT["morning"])

        theirs_p, ours_p, agreed_p = item["priority"], loop["priority"], link.get("priority", "")
        if theirs_p == ours_p:
            link["priority"] = ours_p
        elif ours_p == agreed_p:
            vault.append(("rank", stem, theirs_p))
            link["priority"] = theirs_p
        else:
            ask(f"rank:{stem}:{ours_p or 'none'}", rid, f"{title} has {theirs_p or 'no'} priority in "
                f"Reminders and {ours_p or 'no'} priority in the vault. Change Reminders?",
                op="rank", priority=ours_p)

        want = place(loop)
        if item["list"] != link.get("list", item["list"]):
            link["stay"] = True
        elif want != item["list"] and not link.get("stay"):
            moves.append({"id": rid, "list": want, "title": title})
        link["list"] = item["list"]
    return {"vault": vault, "adds": adds, "moves": moves, "questions": questions, "links": links}


# --- the copy of the list -----------------------------------------------------------------


def snapshot(items: list[dict], links: dict, began: dict, today: date) -> str:
    """The lists as lists/to-do.md. A line that looks like a credential is not copied.

    `began` is the day each routine was first seen repeating. Its "since" is that day and not the
    day it was written, or sessions from before it was a routine would count as missed.
    """
    def line(i: dict) -> str:
        note = " ".join(i["body"].split())
        if looks_like_secret(f"{i['title']}\n{i['body']}"):
            return "(not copied: it looks like a password or key)"
        bits = [i["title"]]
        if i["done"]:
            bits.append(f"done {i['done_on']}")
            # Which session a tick was for, since one can be ticked a day late.
            if i["list"] == ROUTINE and i["due"]:
                bits.append(f"for {i['due']}")
        elif i["due"]:
            bits.append(f"due {i['due']}")
        if i["repeat"]:
            bits.append("repeats " + ", ".join(WEEKDAYS[n - 1].capitalize() for n in i["repeat"]))
        if i["priority"] and not i["done"]:
            bits.append(f"{i['priority']} priority")
        if i["list"] in AREAS["areas"] and len(AREAS["areas"]) > 1:
            bits.append(f"in {i['list']}")
        bits.append(f"since {began.get(i['id']) or i['created']}")
        if i["id"] in links:
            bits.append(f"loop `{links[i['id']]['loop']}`")
        if note.startswith(BY_AI):
            bits.append("added by AI")
        elif note:
            bits.append(f"note: {note[:200]}")
        if i["link"]:
            bits.append(i["link"])
        return " · ".join(bits)

    to_do = sorted((i for i in items if not i["done"]),
                   key=lambda i: (i["due"] or "9999", i["created"] or "", i["title"]))
    done = sorted((i for i in items if i["done"] and i["done_on"]
                   and date.fromisoformat(i["done_on"]) >= today - KEEP_DONE),
                  key=lambda i: (i["done_on"], i["title"]), reverse=True)
    out = ["---", "type: list", "folder: lists", f"synced: {today.isoformat()}", "---", "",
           "# To-dos", "",
           "A copy of the lists in Apple Reminders, rewritten at each sync. Change them there: "
           "an edit here is lost.", ""]
    # Every area goes under Tasks, each line naming its own, so the emails read one list of work.
    # A quiet one gets a heading of its own, which they pass over.
    work = [a for a in AREAS["areas"] if a not in AREAS["quiet"]]
    parts = [(INBOX, [INBOX]), (ROUTINE, [ROUTINE]), (TASKS, work), (READ, [READ])]
    parts += [(a, [a]) for a in AREAS["quiet"]]
    parts += [(PARKED, [PARKED])] * any(i["list"] == PARKED for i in to_do)
    for name, lists in parts:
        out += [f"## {name}", ""]
        out += [f"- [ ] {line(i)}" for i in to_do if i["list"] in lists] or ["Nothing open."]
        out.append("")
    out += ["## Done in the last 30 days", ""]
    out += [f"- [x] {line(i)}" for i in done] or ["Nothing yet."]
    return "\n".join(out) + "\n"


# --- running ------------------------------------------------------------------------------


def load_state() -> dict:
    if STATE.is_file():
        return {"routines": {}, **json.loads(STATE.read_text(encoding="utf-8"))}
    return {"links": {}, "declined": [], "lists": [], "routines": {}}


def save_state(state: dict) -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(STATE)


def read_lists(state: dict) -> list[dict]:
    """Every item on the lists. Each list is made once; one that is missing later is an
    error, since making it again would hide that it was renamed or deleted."""
    items = bridge("read", create=[n for n in LISTS if n not in state["lists"]],
                   also=[PARKED])["items"]
    if state["lists"] != LISTS:
        state["lists"] = list(LISTS)
        save_state(state)
    return items


def look(today: date) -> tuple[list[dict], dict, dict]:
    """Fetch the vault, read the list, and plan."""
    refresh()
    state = load_state()
    items = read_lists(state)
    return items, state, plan(items, read_loops(), state)


def sync(push: bool, dry: bool, today: date) -> list[dict]:
    """One sync. Returns the questions waiting."""
    for _ in range(4):
        refresh()
        state = load_state()
        items = [] if dry and not state["lists"] else read_lists(state)
        for i in items:
            if i["list"] == ROUTINE and i["repeat"] and not i["done"]:
                state["routines"].setdefault(i["id"], today.isoformat())
        p = plan(items, read_loops(), state)
        if dry:
            for kind, stem, due in p["vault"]:
                print(f"  vault: {kind} {stem}{f' {due}' if due else ''}")
            for a in p["adds"]:
                print(f"  add to {a['list']}: {a['title']}, {said(a['due'])}"
                      + (f", {a['priority']} priority" if a["priority"] else ""))
            for m in p["moves"]:
                print(f"  move to {m['list']}: {m['title']}")
            return p["questions"]
        if not push:
            if p["vault"]:
                print(f"  {len(p['vault'])} change(s) from Reminders not saved: run with --push.")
            break
        done = [write_loop(kind, stem, due, today) for kind, stem, due in p["vault"]]
        page = COPY / SNAPSHOT
        page.parent.mkdir(exist_ok=True)
        page.write_text(snapshot(items, p["links"], state["routines"], today), encoding="utf-8")
        if save("From Reminders: " + ("; ".join(done) if done else "the list")):
            for line in done:
                print(f"  {line}")
            break
    else:
        raise Stop("The vault changed four times while saving. The next run tries again.")

    # Without --push the vault has not heard of these changes, so the links stay as they were.
    if push or not p["vault"]:
        state["links"] = p["links"]
    save_state(state)
    if p["moves"]:
        bridge("move", moves=p["moves"])
        for m in p["moves"]:
            if m["id"] in state["links"]:
                state["links"][m["id"]]["list"] = m["list"]
            print(f"  moved to {m['list']}: {m['title']}")
        save_state(state)
    if p["adds"]:
        ids = bridge("add", items=p["adds"])["ids"]
        for a, rid in zip(p["adds"], ids):
            state["links"][rid] = {k: a[k] for k in ("loop", "due", "priority", "list")}
            print(f"  added to {a['list']}: {a['title']}, {said(a['due'])}")
        save_state(state)
    return p["questions"]


def answer(keys: list[str], yes: bool, push: bool, today: date) -> None:
    """Carry out the questions said yes to, or stop asking the ones said no to."""
    _, state, p = look(today)
    open_now = {q["key"]: q for q in p["questions"]}
    for key in keys:
        q = open_now.get(key)
        if not q:
            print(f"  not waiting: {key}")
        elif not yes:
            state["declined"].append(key)
            save_state(state)
            print(f"  left as it is: {key}")
        elif "vault" in q:
            if not push:
                raise Stop("That answer changes the vault, so it needs --push.")
            kind, stem, due = q["vault"]
            line = write_loop(kind, stem, due, today)
            if not save(f"From Reminders: {line}"):
                raise Stop("The vault changed while saving. Run it again.")
            if q["id"] in state["links"]:
                state["links"][q["id"]]["due"] = due
                save_state(state)
            print(f"  {line}")
        else:
            link = state["links"].setdefault(q["id"], dict(p["links"][q["id"]]))
            if q["op"] == "redate":
                bridge("redate", id=q["id"], due=q["due"], time=q["time"])
                link["due"] = q["due"]
            elif q["op"] == "rank":
                bridge("rank", id=q["id"], priority=q["priority"])
                link["priority"] = q["priority"]
            else:
                bridge(q["op"], id=q["id"])
                if q["op"] == "remove":
                    state["links"].pop(q["id"])
            save_state(state)
            print(f"  done in Reminders: {key}")


def add(title: str, due: str | None, time: str | None, note: str, priority: str,
        where: str | None, repeat: list[int], until: str | None, today: date) -> None:
    if any(not i["done"] and i["list"] != INBOX and same(i["title"], title)
           for i in read_lists(load_state())):
        print(f"  already on a list: {title}")
        return
    if repeat and not due:
        # The first of its days after today. isoweekday counts Sunday as 7, EventKit as 1.
        due = next(d.isoformat() for n in range(1, 8)
                   if (d := today + timedelta(days=n)).isoweekday() % 7 + 1 in repeat)
    # A routine belongs to the day, so it gets no hour and no alert unless one is given.
    where, time = where or (ROUTINE if repeat else AREAS["default"]), time or (None if repeat else ALERT["morning"])
    bridge("add", items=[{"title": title, "due": due, "time": time, "priority": priority,
                          "list": where, "repeat": repeat, "until": until, "body": f"{BY_AI}. {note}".strip()}])
    print(f"  added to {where}: {title}" + (f", {said(due)}" if due else "")
          + (", then every " + ", ".join(WEEKDAYS[n - 1].capitalize() for n in repeat) if repeat else "")
          + (f", until {said(until)}" if repeat and until else ""))


def waiting(items: list[dict]) -> dict[str, dict]:
    """The open notes in the Inbox, oldest first, by the key --settle takes."""
    notes = sorted((i for i in items if i["list"] == INBOX and not i["done"]),
                   key=lambda i: (i["created"] or "", i["title"]))
    return {i["id"].split("//")[-1][:8]: i for i in notes}


def show_inbox() -> None:
    notes = waiting(read_lists(load_state()))
    for n, (key, i) in enumerate(notes.items(), 1):
        print(f"{n}. [{key}] {i['title']}" + (f" (due {i['due']})" if i["due"] else "")
              + f", since {i['created']}")
        for more in (i["body"], i["link"]):
            if more:
                print("   " + more.replace("\n", "\n   "))
    if not notes:
        print("The Inbox is empty.")


def settle(answers: list[str]) -> None:
    """File each Inbox note the way the user answered. Checks them all before doing any."""
    notes, steps = waiting(read_lists(load_state())), []
    to_list = {n.lower(): n for n in (*AREAS["areas"], READ)}
    for a in answers:
        key, _, what = a.partition("=")
        what, _, due = what.partition(":")
        if key not in notes:
            raise Stop(f"{key} is not in the Inbox. Run --inbox again.")
        if what not in (*to_list, "done", "drop") or (due and what in ("done", "drop")):
            raise Stop(f"{a}: say {', '.join(to_list)}, each with :YYYY-MM-DD if it has a date, "
                       "or done or drop.")
        steps.append((notes[key], what, date.fromisoformat(due).isoformat() if due else ""))
    for i, what, due in steps:
        if what in to_list:
            to = to_list[what]
            bridge("move", moves=[{"id": i["id"], "list": to}])
            if due:
                bridge("redate", id=i["id"], due=due, time=i["time"] or ALERT["morning"])
            print(f"  {to}: {i['title']}" + (f", {said(due)}" if due else ""))
        else:
            bridge("complete" if what == "done" else "remove", id=i["id"])
            print(f"  {'ticked' if what == 'done' else 'dropped'}: {i['title']}")


def days(text: str) -> list[int]:
    """"mon,thu" as the numbers EventKit counts weekdays by."""
    try:
        return sorted(WEEKDAYS.index(d.strip().lower()[:3]) + 1 for d in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("weekdays with commas between, such as mon,thu") from None


# --- the schedule -------------------------------------------------------------------------


def install(push: bool) -> None:
    uninstall(quiet=True)
    HOME.mkdir(parents=True, exist_ok=True)
    AGENT.parent.mkdir(parents=True, exist_ok=True)
    args = [sys.executable, str(Path(__file__).resolve()), "--scheduled"] + (["--push"] if push else [])
    AGENT.write_bytes(plistlib.dumps({
        "Label": LABEL, "ProgramArguments": args, "StartInterval": EVERY, "RunAtLoad": True,
        "StandardOutPath": str(LOG), "StandardErrorPath": str(LOG),
        "EnvironmentVariables": {"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin",
                                 "BRAIN_REMINDERS_LISTS": ",".join((INBOX, ROUTINE, TASKS, READ))},
    }))
    r = subprocess.run(["launchctl", "bootstrap", f"gui/{os.getuid()}", str(AGENT)],
                       capture_output=True, text=True)
    if r.returncode:
        raise Stop(f"launchctl: {r.stderr.strip()}")
    print(f"Syncing {', '.join(LISTS)} every {EVERY // 60} minutes while this Mac is awake"
          + ("." if push else ", without saving to the vault."))


def uninstall(quiet: bool = False) -> None:
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    AGENT.unlink(missing_ok=True)
    if not quiet:
        print("The sync no longer runs by itself. The lists and the vault are as they were.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--dry-run", action="store_true", help="say what a sync would do")
    g.add_argument("--questions", action="store_true", help="sync, then print what needs a yes")
    g.add_argument("--approve", nargs="+", metavar="KEY", help="carry out these questions")
    g.add_argument("--decline", nargs="+", metavar="KEY", help="stop asking these questions")
    g.add_argument("--add", metavar="TITLE", help="add one item")
    g.add_argument("--inbox", action="store_true", help="print the notes waiting in the Inbox")
    g.add_argument("--settle", nargs="+", metavar="KEY=ANSWER", help="file Inbox notes as answered")
    g.add_argument("--install", action="store_true", help="run every 30 minutes from launchd")
    g.add_argument("--uninstall", action="store_true", help="stop running by itself")
    g.add_argument("--scheduled", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--push", action="store_true", help="save to the vault on GitHub")
    ap.add_argument("--due", type=lambda s: date.fromisoformat(s).isoformat(), help="for --add")
    ap.add_argument("--time", help="for --add, HH:MM")
    ap.add_argument("--repeat", type=days, default=[], help="for --add: weekdays, such as mon,thu")
    ap.add_argument("--until", type=lambda s: date.fromisoformat(s).isoformat(),
                    help="for --repeat: the last day")
    ap.add_argument("--note", default="", help="for --add")
    ap.add_argument("--priority", choices=RANKS, default="", help="for --add")
    ap.add_argument("--list", choices=LISTS, help="for --add: the default area unless given, or Routine with --repeat")
    args = ap.parse_args()
    if sys.platform != "darwin":
        sys.exit("Reminders needs a Mac.")

    HOME.mkdir(parents=True, exist_ok=True)
    today = date.today()
    if args.scheduled:
        if LOG.is_file() and LOG.stat().st_size > 200_000:
            os.truncate(LOG, 0)
        print(f"[{datetime.now().isoformat(timespec='seconds')}] sync", flush=True)
    try:
        if args.install:
            return install(args.push)
        if args.uninstall:
            return uninstall()
        with (HOME / "lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if args.inbox:
                return show_inbox()
            if args.settle:
                return settle(args.settle)
            if args.add:
                return add(args.add, args.due, args.time, args.note, args.priority, args.list, args.repeat, args.until,
                           today)
            if args.approve or args.decline:
                return answer(args.approve or args.decline, bool(args.approve), args.push, today)
            questions = sync(args.push, args.dry_run, today)
        for q in questions:
            print(f"  question: {q['text']}\n    {q['key']}")
        if args.questions and not questions:
            print("  No questions.")
    except (Stop, ValueError, subprocess.TimeoutExpired) as e:
        # Offline is ordinary for a laptop, and the next run catches up.
        print(f"  stopped: {e}", flush=True)
        sys.exit(0 if args.scheduled else 1)


if __name__ == "__main__":
    main()
