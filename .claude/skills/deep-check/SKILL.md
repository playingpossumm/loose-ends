---
name: deep-check
description: The two-weekly review of every to-do, on the Reminders lists and in the vault together. Clears the inbox first, then finds what is missing, what is stuck and what to do next, adds to the list, and asks before changing anything on it. Use when the user says "deep check", "review my to-dos", "what am I missing", or when the Deep Check reminder comes up.
---

# deep-check

Go through everything the user has to do, in one sitting, and leave the list better than it
was. The brief reports what is due. This asks whether the right things are on the list at all.

It runs about every two weeks, on the Mac, with the user there to answer.

Read [CLAUDE.md](../../../CLAUDE.md) first if you have not this session.

## The boundary

The lists in Reminders are the user's: Routine, Tasks and Read. You may **add** to them without asking. You must **ask
before** you change, tick, remove or replace anything on them, and before you change a date in
the vault. An item you would like to reword is a replacement: ask.

## Procedure

**1. Clear the inbox.** Run `/ingest-all`, with its own approval. A check that misses last
night's notes is not a check. If the inbox is empty, say so and go on.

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
  `python scripts/reminders_sync.py --add "TITLE" --due YYYY-MM-DD --note "..."`
  Five at most in one check, unless the user asks for more. A title starts with a verb and
  names the thing. Give a date only if the user gave one or a deadline sets it. `--priority`
  is there when the user says so, and `--repeat mon,thu` puts something on Routine.
- Something with a deadline that the brief should carry is a loop, not only a list item. Write
  it to `loops/open/` as `/ingest` would, with the source this conversation makes, and the
  sync adds it to the list.
- A question from step 2: `--approve KEY` or `--decline KEY`, with `--push`.
- A date or a status in the vault: edit the loop, as `/close` does, then sync again and approve
  the question that raises, since the user has already said yes to it.

**6. Set the next one.** Add "Deep Check" for two weeks from today, at `--time 10:00`, unless
one is already open.

**7. Log** `## [YYYY-MM-DD] deep-check | N added, N changed, N dropped`, then ask before
committing or pushing the vault. What you wrote there reaches the sync and the brief only once
it is pushed.

## Rules

- **Cite in the vault, not in the list.** A loop written here follows every rule in
  `CLAUDE.md`. A reminder's note is one plain sentence.
- **`mem/` is propose only**, here as everywhere. A goal that has expired is something to
  point out, not to rewrite.
- **Silence is a finding.** If nothing is missing or stuck, say so in one line and stop.
- **End with a coverage note:** what you could not judge, and what would settle it.
