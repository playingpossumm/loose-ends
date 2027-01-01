---
name: brief
description: Sort every open task into the four boxes of This Week, the twice-weekly email, as important or not and short or long. Use when the user says "brief", "weekly review", "sort my tasks", or on the schedule.
---

# brief

This Week is the email that arrives at 07:00 on Saturday and Monday. `scripts/week_email.py` builds
it: the deadlines, the days left, the routine and the reading come straight from the vault. Your
part is the one thing code cannot judge, which is where each task belongs in the 2x2.

Check `mem/rules.md` for a `## Brief` section first. Anything there overrides this file.

## Sort

Read every loop in `loops/open/` with `status: open`, the lines under `Tasks` in `lists/to-do.md`,
and `mem/goals.md` and `mem/projects.md`. Put each task in one box:

| | Short, one sitting | Long, more than one |
|---|---|---|
| **Important** | Do first | Plan |
| **Less** | Quick | Later |

**Important** means at least one of these, and nothing else:

- it has `priority: high` or `medium`, or the user gave it a priority in Reminders
- it serves a goal in `mem/goals.md`, going by what the goal says rather than by a likeness
- it is for a person who matters to the user, and has a date
- missing its date would cost something that cannot be got back, such as an application

`priority: low`, or no priority after the user took one off, means less. The user's mark outranks
your reading of the goals.

**Short** means it could be finished in one sitting of about an hour. Learning something, building
something and writing something are long. Sending, booking, buying and deciding are short. When a
task has one clear next step that is short, it is still as long as the whole task.

Leave out: anything under `Routine` or `Read`, a loop with `category: reading`, a `someday` loop,
and anything due more than six weeks away. Order each box by date, then by goal.

## Write

Write `briefs/YYYY-MM-DD.md`, named for today, in exactly this form:

```markdown
# Saturday 9 January 2027

## Do first
- Scholarship Form

## Plan
- Personal Website

## Quick
- Call the Landlord

## Later
- Hardware Project
```

- **Titles exactly as they are** in `title:` or on the list. The email matches on them, and one
  that is reworded is sorted by its priority instead.
- **Nothing else in the file.** No sentences, dates, reasons or sections of your own. The heading,
  the counts and the days late are worked out when the email is sent.
- A box with nothing in it keeps its heading.

Then add 1 to `surfaced:` on every loop you placed, except one acted on since the last brief, and
append to `log.md`: `## [YYYY-MM-DD] brief | <date>`.

Asked for by the user in a session, also show them the four boxes, and ask whether any is wrong.

## How to write for an email

The same register binds every `summary:` field, which the daily reminder prints under its task:
`CLAUDE.md` sets out the rules for that field. Neutral and factual, like a reference entry. State
the fact and stop. Follow Orwell's rules:

1. No metaphor, simile or figure of speech you are used to seeing in print.
2. No long word where a short one will do.
3. Cut every word that can be cut.
4. Active, not passive.
5. Everyday English, not jargon.
6. Break any of these before writing something barbarous.

| Do not write | Write |
|---|---|
| "This has been sitting unresolved for some time" | "Open since 12 August." |
| "It might be worth considering whether to..." | "Decide whether to..." |
| "The deadline is fast approaching" | "Due Sunday." |
| "a number of items" | "four items" |

Headings in the emails are neutral and name no task: "Clear the backlog", with the counts under it.
They are set in `heading()` in `week_email.py`. Asked for on 1 January 2027.

## Rules

- **Never invent a task.** An empty box is fine.
- **Never leave one out** because it is awkward to place. Later is a real answer.
- **Never write a calendar entry**, and never change a date or a priority here.
