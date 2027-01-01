---
name: deep-check
description: The Sunday digest. Goes through the quick notes in the Reminders Inbox with the user and files each one on their answer, then every second week reviews every to-do for what is missing, stuck or too vague. Asks before changing anything on the lists. Use when the user says "deep check", "digest", "go through my inbox", "review my to-dos", "what am I missing", or when the Sunday Digest reminder comes up.
---

# deep-check

Quick notes go into the Inbox in Reminders through the week, unsorted. This is the time they are
read properly. It runs on Sunday, on the Mac, with the user there to answer, in about 20 minutes.

- **Every Sunday:** steps 1 and 2, the digest.
- **Every second Sunday:** the whole of it. Look in `log.md` for the last `deep-check | full`. If
  it is 13 days old or more, or there is none, this is a full one. Say which at the start.

Read [CLAUDE.md](../../../CLAUDE.md) first if you have not this session.

## The boundary

The lists in Reminders are the user's: Inbox, Routine, Read, and
Tasks or the areas it is split into, which `areas.json` names (see `CLAUDE.md`). You may **add** to them without asking. You must **ask
before** you change, tick, remove or replace anything on them, and before you change a date in
the vault. An item you would like to reword is a replacement: ask.

## Procedure

**1. Digest the Inbox.**

```
git -C vault pull --rebase
python scripts/reminders_sync.py --inbox
```

Take every note, oldest first, and put them to the user as one numbered list, with what you
suggest for each in a few words, so that they can answer "1 yes, 2 drop, 3 Friday". Over fifteen,
do the oldest fifteen and say how many are left. Follow a link before suggesting what it is.

| The note is | Suggest | On a yes |
|---|---|---|
| something to do | its area, or Tasks where there are none, with a date if the note gives one | `--settle KEY=AREA:YYYY-MM-DD` |
| something to buy or give, with no date | the wish list, if there is one | `--settle KEY=wishlist` |
| something to read | Read | `--settle KEY=read` |
| something to do every week | Routine, asking which days | `--add "TITLE" --repeat mon,thu`, then `KEY=done` |
| a change to something already there, "move the website to Friday" | that change | make it, then `KEY=done` |
| a thought, a fact, an idea | the vault | `/capture` it word for word with `origin: reminders`, then `KEY=done` |
| a commitment with a deadline that matters | a loop | capture it and write the loop, then `KEY=done` |
| unclear | ask what was meant | as the answer says |
| no longer wanted | drop | `--settle KEY=drop` |

Spend the time on the thoughts, which is what the week had no room for: say what one connects to in
the vault, and ask the one question that would make it more than a line. Not on the errands.

**Nothing leaves the Inbox without an answer.** One the user skips stays for next Sunday.

If they paste in something longer, such as their LINE memo, split it into notes and treat each the
same way. Then run `/ingest-all` for what was captured and anything waiting in `raw/inbox/`, under
one approval. A digest stops here: log it, and ask before committing or pushing the vault.

**2. Bring the two sides together.**

```
python scripts/reminders_sync.py --questions --push
git -C vault pull --rebase
```

The first line syncs and prints any question that is waiting, each with its key. Keep them for
step 4. Leave out `--push` where the user has not allowed the sync to save to the vault; the
list is then read from Reminders but `lists/to-do.md` is not updated, so say it may be behind.

**3. Read** `lists/to-do.md`, every loop in `loops/open/` including `someday`, `loops/dates/`,
`mem/goals.md`, `mem/projects.md`, and the last two briefs. Then look for five things:

| | What it is | Example |
|---|---|---|
| **Missing** | a goal, a project or a date in the next six weeks with nothing on the list that moves it | a goal due this quarter whose only loop is `someday` |
| **Stuck** | open more than two weeks with no date, moved twice or more, or in four briefs or more | an article carried from brief to brief |
| **Too vague** | an item nobody could start from its wording | "Website", where what goes on it is not recorded |
| **Clashing** | duplicates, or more due on one day than one day holds | five things due on the last day of the month |
| **Misplaced** | a priority or a status that does not fit the goal it serves | the first goal's only loop, parked as `someday` |

Judge by what the user wrote, not by what a tidy list would have. An errand needs no goal
behind it.

**4. Put it to the user as one numbered list**, most important first, ten at most, so that
they can answer "1 yes, 2 drop, 3 Friday". One line each: what you found, then what you
suggest. Include the questions from step 2. Ask what you need for a next step, such as what
the project builds; do not fill it in yourself.

**5. Act on the answers at once.**

- A new item, or the first steps of a vague one:
  `python scripts/reminders_sync.py --add "TITLE" --due YYYY-MM-DD --list AREA --note "..."`
  Five at most in one check, unless the user asks for more. A title starts with a verb and
  names the thing. Give a date only if the user gave one or a deadline sets it. `--priority`
  is there when the user says so, and `--repeat mon,thu` puts something on Routine.
- Something with a deadline that the brief should carry is a loop, not only a list item. Write
  it to `loops/open/` as `/ingest` would, with the source this conversation makes, and the
  sync adds it to the list.
- A question from step 2: `--approve KEY` or `--decline KEY`, with `--push`.
- A date or a status in the vault: edit the loop, as `/close` does, then sync again and approve
  the question that raises, since the user has already said yes to it.

**6. Log** `## [YYYY-MM-DD] deep-check | digest: N filed`, or for the whole of it
`## [YYYY-MM-DD] deep-check | full: N filed, N added, N changed, N dropped`, then ask before
committing or pushing the vault. What you wrote there reaches the sync and the brief only once
it is pushed.

## Rules

- **Cite in the vault, not in the list.** A loop written here follows every rule in
  `CLAUDE.md`. A reminder's note is one plain sentence.
- **`mem/` is propose only**, here as everywhere. A goal that has expired is something to
  point out, not to rewrite.
- **Silence is a finding.** If nothing is missing or stuck, say so in one line and stop.
- **End with a coverage note:** what you could not judge, and what would settle it.
