"""Build the two emails, This Week and the daily reminder, from the vault.

This Week has four parts: deadlines, priorities as a 2x2, how the routine is being kept, and what
is saved to read. Dates, counts and days left are worked out here for the morning the email arrives, so
they are right whoever wrote the brief and whenever. The one judgement in it, which box of the
2x2 a task belongs in, comes from the newest file in briefs/, written by the /brief skill. With
no recent brief, or for a task it does not name, the box comes from the task's own priority and
category, so the email goes out with Claude off.

It reads loops/open, loops/dates and lists/to-do.md, the copy of the Reminders lists.

    python scripts/week_email.py                       # print the text version for tomorrow
    python scripts/week_email.py --html out.html       # write the page, to look at

The headings are neutral and name no task: see heading(). Styles are inline, because Gmail drops
most of what is in a stylesheet once a message has been sent on.
"""

from __future__ import annotations

import argparse
import html
import os
import re
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VAULT = Path(os.environ.get("BRAIN_VAULT", ROOT / "vault")).resolve()

# How far ahead the deadlines go, and how far the 2x2 looks for dated work.
DEADLINES = timedelta(days=28)
PLANNED = timedelta(days=42)
# Late ones are cut before coming ones are, each with its own limit.
MOST_LATE, MOST_AHEAD = 7, 7
MOST_IN_BOX = 5
# A brief older than this sorted a different list.
BRIEF_AGE = timedelta(days=4)
# The nightly pass runs every day, so a week without a clean one means it has stopped.
STALE = timedelta(days=7)

BOXES = ("Do first", "Plan", "Quick", "Later")
WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
# How far back the routine is counted. The copy of the lists keeps ticks for 30 days.
HISTORY = timedelta(days=28)
SHORT_KINDS = ("purchases", "personal-admin")

NAVY, INK, MUTE, HAIR, RED, TINT = "#0b2545", "#1f2328", "#6a727c", "#dfe3e7", "#a4262c", "#f3f6fa"
SANS, SERIF = "Arial,Helvetica,sans-serif", "Georgia,serif"
TABLE = "<table width='100%' cellpadding='0' cellspacing='0' style='border-collapse:collapse'>"

LINK = re.compile(r"<(https?://[^>]+)>|\[[^\]]*\]\((https?://[^)]+)\)|(?<![(<])(https?://\S+)")


# --- reading ------------------------------------------------------------------------------


def field(text: str, name: str) -> str:
    end = text.find("\n---", 3)
    m = re.search(rf"^{name}:[ \t]*(.*?)[ \t]*\r?$", text[:end] if end != -1 else "", re.M)
    return m.group(1).strip("\"'") if m else ""


def as_date(iso: str) -> date | None:
    return date.fromisoformat(iso) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", iso) else None


def open_loops(folder: str = "open") -> list[dict]:
    out = []
    for p in sorted((VAULT / "loops" / folder).glob("*.md")):
        text = p.read_text(encoding="utf-8", errors="replace")
        if field(text, "status") not in (("open",) if folder == "open" else ("open", "")):
            continue
        link = LINK.search(text)
        minutes = re.search(r"(\d+) minutes", field(text, "summary"))
        out.append({
            "title": field(text, "title") or p.stem, "due": as_date(field(text, "due")),
            "priority": field(text, "priority"), "kind": field(text, "category"), "loop": True,
            "link": next((g for g in link.groups() if g), "") if link else "",
            "minutes": int(minutes.group(1)) if minutes else None,
        })
    return out


def from_lists() -> tuple[list[dict], list[dict]]:
    """What was written by hand in Reminders, and the routine: each with its weekdays, the day it
    began, the next one due, and the sessions ticked."""
    p = VAULT / "lists" / "to-do.md"
    mine, routine, ticked, section = [], [], {}, ""
    for line in p.read_text(encoding="utf-8").splitlines() if p.is_file() else []:
        if line.startswith("## "):
            section = line[3:]
        if not re.match(r"- \[[ x]\] (?!\(not copied)", line):
            continue
        title, *bits = line[6:].split(" · ")
        find = lambda start: next((b[len(start):] for b in bits if b.startswith(start)), "")
        if line.startswith("- [x]"):
            if session := as_date(find("for ")):
                ticked.setdefault(title.casefold(), set()).add(session)
        elif section == "Routine":
            days = [WEEK.index(d) for d in find("repeats ").split(", ") if d in WEEK]
            if days:
                routine.append({"title": title, "days": days, "next": as_date(find("due ")),
                                "since": as_date(find("since "))})
        elif section in ("Tasks", "Read") and not find("loop "):
            rank = next((b.split()[0] for b in bits if b.endswith(" priority")), "")
            mine.append({"title": title, "due": as_date(find("due ")), "priority": rank,
                         "kind": "reading" if section == "Read" else "", "loop": False,
                         "link": "", "minutes": None})
    for r in routine:
        r["done"] = ticked.get(r["title"].casefold(), set())
    return mine, routine


def in_inbox() -> int:
    """Quick notes waiting in the Reminders Inbox for the next digest."""
    p = VAULT / "lists" / "to-do.md"
    m = re.search(r"^## Inbox\n(.*?)(?=^## |\Z)", p.read_text(encoding="utf-8") if p.is_file() else "",
                  re.M | re.S)
    return len(re.findall(r"^- \[ \] ", m.group(1), re.M)) if m else 0


def stopped_since(day: date) -> date | None:
    """When the nightly pass last finished, if that is long enough ago to have stopped. From the
    run log, not log.md, where a pass with an empty inbox writes nothing."""
    p = ROOT / "autopilot.log"
    runs = re.findall(r"^\[(\d{4}-\d{2}-\d{2})T[0-9:]+\] ingest: ok$",
                      p.read_text(encoding="utf-8", errors="replace") if p.is_file() else "", re.M)
    last = date.fromisoformat(runs[-1]) if runs else None
    return last if last and day - last >= STALE else None


def sorted_by_brief(day: date) -> dict[str, str]:
    """{title: box} from the newest brief, when it is recent enough to trust."""
    files = sorted((VAULT / "briefs").glob("????-??-??*.md"))
    if not files or day - date.fromisoformat(files[-1].name[:10]) > BRIEF_AGE:
        return {}
    out, box = {}, ""
    for line in files[-1].read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            box = line[3:].strip()
        elif line.startswith("- ") and box in BOXES:
            out[line[2:].strip().casefold()] = box
    return out


def box_for(i: dict) -> str:
    """Where a task goes when no brief has placed it."""
    short = (not i["loop"] or i["kind"] in SHORT_KINDS or (i["minutes"] or 99) <= 30)
    if i["priority"] in ("high", "medium"):
        return "Do first" if short or i["priority"] == "high" else "Plan"
    return "Quick" if short else "Later"


# --- words --------------------------------------------------------------------------------


def status(due: date, day: date) -> str:
    n = (due - day).days
    if n < 0:
        return f"{-n} day{'s' if n != -1 else ''} late"
    return "Today" if n == 0 else "Tomorrow" if n == 1 else f"{n} days left"


def short(d: date, day: date) -> str:
    return f"{d.day} {d:%b}" + (f" {d.year}" if abs((d - day).days) > 300 else "")


def long(d: date) -> str:
    return f"{d:%A} {d.day} {d:%B} {d.year}"


def heading(late: int, this_week: int, ahead: int) -> tuple[str, str]:
    """The heading and the line under it. Neutral, and never naming a task."""
    top = ("Clear the backlog" if late >= 3 else "Catch up" if late else
           "Deadlines this week" if this_week else "Nothing due this week")
    counts = [f"{late} late"] * bool(late) + [f"{ahead} coming up"] * bool(ahead)
    return top, (", ".join(counts) or "No dates in the next four weeks") + "."


def sessions(r: dict, day: date) -> list[tuple[date, bool]]:
    """A routine's sessions over the last four weeks, oldest first, and whether each was done."""
    # The day it was added is not held against it: its first session may be days away.
    start = max(day - HISTORY, (r["since"] or day) + timedelta(days=1))
    due = {start + timedelta(days=n) for n in range((day - start).days)}
    due = {d for d in due if d.weekday() in r["days"]} | {d for d in r["done"] if day - HISTORY <= d < day}
    return [(d, d in r["done"]) for d in sorted(due)]


def routine_line(past: dict[str, list[tuple[date, bool]]], day: date) -> str:
    """One line on how the routine went, or nothing before it has a past."""
    week = [done for s in past.values() for d, done in s if d >= day - timedelta(days=7)]
    missed = {t: sum(not done for _, done in s) for t, s in past.items()}
    most = max(missed.values(), default=0)
    worst = [t for t, n in missed.items() if n == most]
    line = f"{sum(week)} of {len(week)} done in the last 7 days." if week else ""
    if most >= 2 and len(worst) == 1:
        line += f" {worst[0]} is missed most."
    return line.strip()


# --- the page, shared with due_check.py ---------------------------------------------------


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def title_html(title: str, link: str = "") -> str:
    return (f"<a href='{esc(link)}' style='color:{NAVY};text-decoration:underline'>{esc(title)}</a>"
            if link else f"<span style='color:{NAVY}'>{esc(title)}</span>")


def section(n: int, name: str, body: str) -> str:
    return (f"<div style='font:700 15px {SANS};color:{NAVY};margin:34px 0 10px'>"
            f"{n}. {name}</div>{body}" if n else f"<div style='margin-top:26px'>{body}</div>")


def head_row(*cells: tuple[str, str]) -> str:
    return "<tr>" + "".join(
        f"<td style='font:400 12px {SANS};color:{MUTE};padding:0 0 7px;text-align:{side};"
        f"border-bottom:1px solid {INK}'>{name}</td>" for name, side in cells) + "</tr>"


def task_row(i: dict, day: date, detail: str = "") -> str:
    late = i["due"] < day
    cell = f"padding:11px 0;border-bottom:1px solid {HAIR};vertical-align:top;"
    more = (f"<div style='font:400 13px/1.45 {SANS};color:{MUTE};margin-top:3px'>{esc(detail)}</div>"
            if detail else "")
    return (f"<tr><td style='{cell}font:400 15px {SANS};padding-right:10px'>"
            f"{title_html(i['title'], i.get('link', ''))}{more}</td>"
            f"<td style='{cell}font:400 14px {SANS};color:{MUTE};white-space:nowrap;"
            f"padding-right:16px'>{short(i['due'], day)}</td>"
            f"<td style='{cell}font:{700 if late else 400} 14px {SANS};color:{RED if late else INK};"
            f"white-space:nowrap;text-align:right'>{status(i['due'], day)}</td></tr>")


def page(kicker: str, top: str, under: str, body: str, foot: str) -> str:
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'></head>"
        "<body style='margin:0;padding:0;background:#ffffff'>"
        "<div style='max-width:600px;margin:0 auto;padding:26px 20px 36px;background:#ffffff'>"
        f"<div style='font:400 13px {SANS};color:{MUTE}'>{kicker}</div>"
        f"<div style='font:400 28px/1.2 {SERIF};color:{NAVY};margin:10px 0 8px'>{top}</div>"
        f"<div style='font:400 15px/1.55 {SANS};color:{INK}'>{under}</div>{body}"
        f"<div style='font:400 12px/1.5 {SANS};color:{MUTE};margin-top:26px'>{foot}</div>"
        "</div></body></html>")


# --- This Week ----------------------------------------------------------------------------


def boxes(items: list[dict], day: date) -> dict[str, list[str]]:
    placed, out = sorted_by_brief(day), {b: [] for b in BOXES}
    rank = {"high": 0, "medium": 1, "low": 2}
    for i in sorted(items, key=lambda i: (rank.get(i["priority"], 3), i["due"] or date.max, i["title"])):
        if i["kind"] != "reading" and not (i["due"] and i["due"] > day + PLANNED):
            out[placed.get(i["title"].casefold()) or box_for(i)].append(i["title"])
    return out


def grid(filled: dict[str, list[str]]) -> str:
    label = f"font:400 12px {SANS};color:{MUTE};"

    def cell(name: str) -> str:
        names = filled[name][:MOST_IN_BOX]
        more = len(filled[name]) - len(names)
        lines = "".join(f"<div style='font:400 14px/1.35 {SANS};color:{INK};padding:3px 0'>{esc(n)}</div>"
                        for n in names)
        lines += f"<div style='{label}padding-top:3px'>{more} more</div>" if more > 0 else ""
        return (f"<td width='44%' style='vertical-align:top;padding:13px 12px 14px;border:1px solid {HAIR};"
                f"{f'background:{TINT}' if name == 'Do first' else ''}'>"
                f"<div style='font:700 14px {SANS};color:{NAVY};margin-bottom:4px'>{name}</div>"
                f"{lines or f'<div style={chr(39)}{label}{chr(39)}>None</div>'}</td>")

    side = f"{label}width:58px;padding:14px 8px 0 0;vertical-align:top"
    return (f"{TABLE}<tr><td></td><td style='{label}padding:0 12px 6px'>Short</td>"
            f"<td style='{label}padding:0 12px 6px'>Long</td></tr>"
            f"<tr><td style='{side}'>Important</td>{cell('Do first')}{cell('Plan')}</tr>"
            f"<tr><td style='{side}'>Less</td>{cell('Quick')}{cell('Later')}</tr></table>")


def build(day: date) -> tuple[str, str, str]:
    """Subject, plain text and HTML of This Week, for the morning it arrives."""
    mine, routine = from_lists()
    items = open_loops() + mine
    # Birthdays and the like are listed as they come up. They are not work, so they are never late
    # and never in the 2x2.
    occasions = [i for i in open_loops("dates") if i["due"] and i["due"] >= day]
    dated = sorted((i for i in items + occasions if i["due"] and i["due"] <= day + DEADLINES),
                   key=lambda i: (i["due"], i["title"]))
    late = [i for i in dated if i["due"] < day]
    ahead = [i for i in dated if i["due"] >= day]
    top, under = heading(len(late), sum(i["due"] <= day + timedelta(days=7) for i in ahead), len(ahead))
    filled = boxes(items, day)
    reading = [i for i in items if i["kind"] == "reading"]
    waiting = sum("status: uncompiled" in p.read_text(encoding="utf-8", errors="replace")
                  for p in (VAULT / "raw" / "inbox").glob("*.md"))

    parts, text = [], [f"This Week, {long(day)}", "", top, under, ""]
    if dated:
        rank = {"high": 0, "medium": 1}
        kept = sorted(late, key=lambda i: (rank.get(i["priority"], 2), i["due"], i["title"]))[:MOST_LATE]
        shown = [i for i in late if i in kept] + ahead[:MOST_AHEAD]
        more = len(dated) - len(shown)
        rows = "".join(task_row({**i, "link": ""}, day) for i in shown)
        if more:
            rows += (f"<tr><td colspan='3' style='font:400 13px {SANS};color:{MUTE};padding:10px 0'>"
                     f"{more} more in Reminders</td></tr>")
        parts.append(("Deadlines", TABLE + head_row(("Task", "left"), ("Due", "left"), ("Status", "right"))
                      + rows + "</table>"))
        text += ["DEADLINES"] + [f"  {i['title']}: {short(i['due'], day)}, {status(i['due'], day)}"
                                 for i in shown] + ([f"  {more} more in Reminders"] if more else []) + [""]
    if any(filled.values()):
        parts.append(("Priorities", grid(filled)))
        text += ["PRIORITIES"] + [f"  {b}: {', '.join(t)}" for b, t in filled.items() if t] + [""]
    if routine:
        routine.sort(key=lambda r: (r["next"] or date.max, r["title"]))
        past = {r["title"]: sessions(r, day) for r in routine}
        line = routine_line(past, day)
        cell = f"padding:11px 0;border-bottom:1px solid {HAIR};white-space:nowrap;"
        rows, words = "", []
        for r in routine:
            went = past[r["title"]]
            dots = "".join(f"<span style='color:{NAVY if done else '#c3c9d0'}'>{'&#9679;' if done else '&#9675;'}</span>"
                           for _, done in went[-12:]) or f"<span style='font:400 14px {SANS};color:{MUTE}'>New</span>"
            count = f"{sum(done for _, done in went)} of {len(went)}" if went else ""
            # One left from an earlier day is still waiting to be ticked.
            n = r["next"]
            when = ("" if not n else "Today" if n <= day else "Tomorrow" if (n - day).days == 1 else
                    f"{n:%a}" if (n - day).days < 7 else short(n, day))
            rows += (f"<tr><td style='{cell}font:400 15px {SANS};color:{NAVY}'>{esc(r['title'])}</td>"
                     f"<td style='{cell}font:400 15px {SANS};letter-spacing:2px'>{dots}</td>"
                     f"<td style='{cell}font:400 14px {SANS};color:{INK}'>{count}</td>"
                     f"<td style='{cell}font:400 14px {SANS};color:{MUTE};text-align:right'>{when}</td></tr>")
            words.append(f"  {r['title']}: {count + ' done, ' if count else 'new, '}next {when.lower() if when in ('Today', 'Tomorrow') else when}")
        note = f"<div style='font:400 14px/1.5 {SANS};color:{INK};margin:-2px 0 12px'>{esc(line)}</div>" if line else ""
        parts.append(("Routine", note + TABLE + head_row(("Session", "left"), ("Last 4 weeks", "left"),
                                                         ("Done", "left"), ("Next", "right")) + rows + "</table>"))
        text += ["ROUTINE"] + [f"  {line}"] * bool(line) + words + [""]
    if reading:
        cell = f"padding:11px 0;border-bottom:1px solid {HAIR};"
        parts.append(("Reading", TABLE + head_row(("Title", "left"), ("Time", "right")) + "".join(
            f"<tr><td style='{cell}font:400 15px {SANS}'>{title_html(i['title'], i['link'])}</td>"
            f"<td style='{cell}font:400 14px {SANS};color:{MUTE};text-align:right;white-space:nowrap'>"
            f"{str(i['minutes']) + ' min' if i['minutes'] else ''}</td></tr>" for i in reading) + "</table>"))
        text += ["READING"] + [f"  {i['title']}" + (f", {i['minutes']} min" if i["minutes"] else "")
                               + (f"\n    {i['link']}" if i["link"] else "") for i in reading] + [""]

    foot = "Tick or change anything in Reminders."
    if notes := in_inbox():
        foot += f" {notes} note{'s' if notes != 1 else ''} in your Inbox for the next digest."
    if waiting:
        foot += f" {waiting} note{'s' if waiting != 1 else ''} waiting to be filed: run /ingest-all."
    if last := stopped_since(day):
        foot += f" Notes were last filed on {last.day} {last:%B}, so the nightly run may have stopped."
    body = "".join(section(n, name, part) for n, (name, part) in enumerate(parts, 1))
    return (f"{top}: {under[:-1]}" if late or ahead else top,
            "\n".join(text + [foot]), page(f"This Week &nbsp;|&nbsp; {long(day)}", top, under, body, foot))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--day", type=date.fromisoformat, default=date.today() + timedelta(days=1),
                    help="the morning it arrives; tomorrow unless given")
    ap.add_argument("--html", metavar="FILE", type=Path, help="write the page here as well")
    args = ap.parse_args()
    subject, text, page_html = build(args.day)
    print(f"Subject: {subject}\n\n{text}")
    if args.html:
        args.html.write_text(page_html, encoding="utf-8")


if __name__ == "__main__":
    main()
