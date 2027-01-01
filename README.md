<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo.svg" alt="loose ends" width="440">
  </picture>
</p>

<p align="center">A second brain that records what you know and tracks what you said you would do.</p>

You send it articles, notes, files and conversations, and it reads each one, writes a page for
it, and answers questions about anything it has read, citing the page that every claim came
from.

It also picks out whatever you said you would do and never closed, then emails it back to you
on a schedule until you either finish it or drop it. Those are the **loops** in the name, and
they are things like an article you saved and never opened, a deadline mentioned once in
passing, or a message you still owe someone. You never type one yourself, because they come
out of material you captured for some entirely different reason.

**Requirements:** Claude Code, and either a machine you use most days or a free GitHub account
to run the schedule. No API keys, no server, no database, no vector store, no monthly cost.

## Install

```bash
git clone https://github.com/playingpossumm/loose-ends.git
cd loose-ends
python -m venv .venv
.venv/Scripts/python -m pip install -r mcp/requirements.txt   # Scripts/ is bin/ on macOS and Linux
python scripts/install_hooks.py
python scripts/init_vault.py
```

`install_hooks.py` is the step people skip, and it is the one that keeps private content out
of a public repository. It installs a pre-commit hook that refuses anything staged from
`vault/`, any generated export, and any `.env` file, whether the path was matched by an
ignore rule or forced past one with `git add -f`. The hook also reads what is being committed
rather than trusting the filename, so an export saved under an innocent name is caught too.
Check it is active with `python scripts/install_hooks.py --check`.

Keep the vault as its own private repository:

```bash
cd vault && git init && git add -A && git commit -m "empty vault"
gh repo create my-vault --private --source=. --push
cd ..
```

Open Claude Code in the project root, which is the only place the commands exist, and then run
`/bootstrap`. That is an interview filling `mem/` with your goals, projects, people and rules,
and it takes about twenty minutes, though you can stop partway through and resume later. Until
it has run, everything the system writes back to you is generic.

## Commands

| | |
|---|---|
| `/capture` | Record a link, file, note, or the current conversation. |
| `/ingest` | Compile one source. Shows its plan first. |
| `/ingest-all` | Compile every source waiting, under one approval. Pulls the vault and drains Telegram first. |
| `/ask` | Answer a question with citations, and state what the vault does not cover. |
| `/close` | Produce the artifact that finishes a loop, then file it. |
| `/brief` | Sort every open task into the 2x2 of This Week. |
| `/deep-check` | Digest the Reminders Inbox on Sunday, and every second week review every to-do. |
| `/lint` | Check citations, links, orphans, stale claims, synthesis gaps. |
| `/bootstrap` | The interview that fills `mem/`. |
| `/unsource` | Remove a source and reverse every change it caused. |

## Architecture

Anything you send goes through two separate steps, capture and then compilation. Capture
writes it straight into `raw/` without reading it, so it finishes in a second and cannot fail
on a source it does not understand. Compilation reads that file later, writing a page for the
source, updating every existing page the source touches, and opening a loop for anything you
said you would do.

```
capture → raw/ → compile ─┬→ wiki/  → ask
                          │
                          └→ loops/ → brief → nudge → close
```

### Two stores

`wiki/` holds what you have read, and since every page in it was written from something in
`raw/`, recompiling rebuilds the whole store exactly as it was. `mem/` holds your goals,
projects, people and rules, which nothing can rebuild, so the compiler is never allowed to
write there and proposes changes for you to accept instead.

| | `wiki/` | `mem/` |
|---|---|---|
| Written by | the compiler | you |
| Rebuildable from `raw/` | yes | no |
| A contradiction is | a finding: keep both, record it | an error: reported for you to fix |
| The compiler may | write freely | propose only |

### Layout

Your own knowledge and memory go into `vault/`, a private repository you set up separately and
which is gitignored here. Every compilation lands as a commit in it, so you can read the diff
of what a source changed and revert it when it turns out to be wrong.

```
loose-ends/              the system. shareable.
├─ .claude/skills/       the ten commands
├─ mcp/ scripts/ docs/
├─ CLAUDE.md             the schema the model follows
├─ .env                  credentials. gitignored.
└─ vault/                content. gitignored here; a separate private repository.
   ├─ raw/               what you captured, unchanged. never edited.
   ├─ wiki/              sources, entities, concepts
   ├─ loops/             open, dated, closed
   ├─ mem/               profile, goals, projects, people, rules
   ├─ .github/workflows/ the schedule, when it runs on GitHub
   └─ index.md  log.md   generated catalogue, and a record of what happened
```

### Search

Two mechanisms work together, both of them reading plain files on disk. The first is
`index.md`, a generated catalogue listing every page with its one-line summary and grouped by
subject, which a question is matched against to narrow a few hundred pages down to a handful.
`grep` then reads the full text of those few pages for anything the summaries did not say.

Both sit behind a single interface, so replacing them with a vector store means changing one
file, though at a few hundred pages there is nothing to gain from doing so.

## Automation

`/brief` writes a brief whenever you ask for one, and the schedule below sends one without
being asked, which matters because remembering to run `/brief` is the exact habit the brief
exists to replace.

The schedule runs in one of two places, both free. Windows tasks on your own laptop need
nothing beyond this repository, though a laptop asleep at the scheduled minute runs the job
late, which is what the safeguards further down are for. GitHub Actions in your private vault
repository run the same scripts on GitHub's machines, so nothing waits for the laptop.

A brief arrives at **07:00 on Saturday and 07:00 on Monday** either way, having been written
the evening before, held out of the inbox overnight by a Gmail filter, and released the next
morning by an Apps Script trigger, so arrival never depends on the machine that wrote it. The
setup for all of it is in [`docs/setup.md`](docs/setup.md).

### Windows tasks

```
python scripts/install_schedule.py --day FRI,SUN --time 19:00
```

That registers the five tasks below, and since every day and time in it is an argument,
running it again with different values replaces all five.

| Task | Runs | Does |
|---|---|---|
| `Capture` | daily 18:00 | drains Telegram, compiles what triage allows |
| `WeeklyBrief` | Fri and Sun 19:00 | writes the brief, queues it for the morning |
| `BriefCatchup` | Sat and Mon 06:00 | reruns a failed evening, or revises and re-queues |
| `NudgeMorning` | daily 07:00 | due today and overdue |
| `NudgeEvening` | daily 19:30 | the same, for loops marked `nudge: evening` |

### GitHub Actions

The base case used here since 13 October 2026 is five workflows in the vault repository, with
Claude Code running on your subscription through a token made by `claude setup-token`.

| Workflow | Runs | Does |
|---|---|---|
| `Compile` | daily 18:07 | drains Telegram, compiles what triage allows |
| `Brief` | Fri and Sun 19:03 | writes the brief, queues it for the morning |
| `Brief` | Sat and Mon 05:33 | sends the brief directly if the evening run did not |
| `Nudges` | daily 06:52 and 19:27 | due today and overdue, and in the morning the Telegram checklist |
| `Telegram` | as each update arrives | saves a message, or applies a checklist tap |
| `Capture` | by hand | drains Telegram, for when the relay is off |

The times are kept by a clock in the Telegram relay, an Apps Script trigger that checks every
five minutes and starts each workflow on time. GitHub's own schedule is kept as the fallback
and stands down while the clock is running, because from 30 November 2026 it started runs 12
to 22 hours late and dropped some, so a morning reminder arrived in the evening or not at all.
The minutes sit just off the hour from when GitHub's schedule was the only one, and the
morning catch-up still covers a brief whose evening run failed. A run that fails emails you a
link to itself.

### Triage

The daily evening pass compiles what it can safely handle without you and leaves everything
else alone, planning each source first and then deciding from what that plan would write.

| The plan writes | Then |
|---|---|
| `wiki/` only | compiled |
| a dated loop, or a change to a date already recorded | held |
| anything in `mem/` | held |
| a claim contradicting an existing page | held |
| something that reads more than one way | held |

A wrong `wiki/` page only costs a regeneration, whereas a wrong date costs a reminder that
never arrives, which is why anything touching a date waits for you.

Held sources stay where they are in `raw/inbox/`, so whatever is still sitting there after a
pass is exactly what waited, and This Week says how many there are.
Running `/ingest-all` clears the backlog whenever you are ready to go through it.

### Reliability

On the laptop a task only runs while the machine is on, so the schedule assumes it will
sometimes miss.

- Runs at 19:00, delivered 07:00, so the machine is awake when it matters
- Overrides the three Windows defaults that would skip a run on battery, on unplugging, or
  after a miss
- Waits up to ten minutes for a network before starting
- Stops rather than half-running if the network never arrives
- Retries each stage, twice for capture and mail, once for the brief
- Repeats the full pass next morning if the evening failed
- Emails what broke and the command that fixes it

The nudges get the same network wait, the same retries and the same failure email, and a
machine that was switched off will run its missed tasks at the next startup.

On GitHub nothing sleeps, so what remains of that list is the retries and the failure email.
A compile or brief that fails partway there commits only its run log, never half of its work.

### This Week

The email on Saturday and Monday has four parts: deadlines with the days left or late, every open
task in a 2x2 of important against short, how the routine was kept over the last four weeks, and
what is saved to read.
`scripts/week_email.py` builds it from the vault, counting the days from the morning it arrives.
Claude's part is the 2x2 alone, through `/brief`. If that fails twice, the email goes out sorted by
each task's own priority.

### Nudges

A nudge is a short deadline reminder arriving on the exact day something is due, and it sends
the thing itself back to you rather than only naming it, so an article you saved and never
opened comes with its link attached. Without it a vault is simply where saved things go to
accumulate.

One goes out on the due date, then again on days **1, 3, 7 and 14** after it passes for as
long as the item is still open, with day 14 marked as the last one you will get. Nothing due
in the future ever appears here, since that is the brief's job.

Most days it sends nothing at all, which is deliberate, because a daily message that usually
says nothing due trains you to ignore the channel and then the one that matters gets ignored
along with it.

A loop can pick its own window with `nudge: morning` or `nudge: evening`, so that reading
arrives at 19:30 and anything needing an office to be open arrives at 07:00.

Nudges follow the same writing rules as the brief, and since the only model-authored text in
one is the loop's `summary:` field, those rules are enforced on that field by the frontmatter
contract in [`CLAUDE.md`](CLAUDE.md), which bars repeating the due date that is printed beside
the title anyway, bars relative dates and em dashes, and bars any clause arguing why the item
matters.

## Capture

There are five ways in and all of them write the same thing, a single markdown file in
`raw/inbox/` holding the text, where it came from and when it arrived. Nothing is read until
compilation, so capture cannot fail on a source it does not understand.

| Method | Use | Setup |
|---|---|---|
| Move a file into `vault/raw/inbox/` | anything on the machine | none |
| `/capture` | a link, a note, the current conversation | none |
| Obsidian Web Clipper | articles from a browser | 15 min |
| Telegram | anything, from a phone | 5 min |
| `brain_capture` over MCP | from any other project | one command |

Before anything reaches disk, capture refuses labelled credentials such as `password:`,
`api key =`, seed phrases and PEM private key blocks, because the vault is a git repository
and a password is far easier to never store than it is to remove afterwards.

### Telegram

Send anything to your own bot from a phone and it lands in `raw/inbox/` within a minute or
two, through an optional relay, which is a Google Apps Script web app that receives each
message as it is sent and hands it to the vault's Telegram workflow. Without the relay, the
evening drain files it the same day, because Telegram holds bot messages for 24 hours and
nothing has to be running when you send.

It takes text, links, forwarded messages, images and PDFs, recording who originally sent a
forwarded message, and it accepts messages from your own chat id only, capturing whatever you
send without ever replying to it.

Each morning the bot also sends a checklist of what is due by Sunday and anything overdue, as
a numbered list with a button per number. Tapping a number closes that loop as `/close` would
record it, and tapping it again reopens it. With the relay the tick shows at once, and without
it at the next drain.

## Your lists in Apple Reminders

Your to-dos live in Apple Reminders, where you type them, tick them and get their alerts on the
phone with nothing here running. While the Mac is awake, `scripts/reminders_sync.py` keeps the
lists and the vault in step every 30 minutes.

| List | Holds |
|---|---|
| Inbox | quick notes, unsorted, until the Sunday digest |
| Routine | what repeats, on set days of the week |
| Tasks | one-off, with a date or without. It can be split into areas, such as School and Projects |
| Read | articles and books saved to read |

| You | Then |
|---|---|
| write an item | it stays yours: copied to `lists/to-do.md`, and never made into a loop |
| tick an item the vault added | the loop closes, and unticking reopens it |
| change that item's date or priority | the loop follows |
| move an item to another list | it stays where you put it |

In the other direction, every open loop is added to Tasks or Read, with a priority mark if it
serves a goal and a note that begins "Added by AI". One set to `someday` is parked: it stays in
the vault and off the phone. A date that changes in the vault, or a loop closed there, becomes a question
that a session asks, and nothing is changed, ticked or removed until you say yes.

On Sunday `/deep-check` goes through the Inbox with you and files each note as you answer: a
task, something to read, a routine, or a page in the vault. Every second week it goes on to look
across the lists, the loops and your goals for what is missing, stuck or too vague to start.

It needs a Mac, and no model. Setup is in
[`docs/setup.md`](docs/setup.md#your-lists-in-apple-reminders).

## MCP server

Register it once and `brain_search`, `brain_read`, `brain_loops` and `brain_capture` become
available from any project rather than only from this folder, while the commands that write
stay here, where you can read a plan before it is applied. Registering it takes one command,
which is given in
[`docs/setup.md`](docs/setup.md#4-reach-it-from-your-other-projects-recommended).

## Changelog

### 2027-01-01
- Tasks can be split into areas of life, each a list of its own, set in a file kept out of the
  repository. One can be quiet, such as a wish list, and is left out of the emails.
- A routine can end on a date, and is counted from the day it began to repeat.
- An Inbox list in Reminders takes quick notes, and `/deep-check` digests it on Sunday. Nothing
  leaves it without an answer, and This Week says how many notes are waiting.
- Both emails have a new look and a neutral heading that names no task. The twice-weekly one,
  now This Week, is built from the vault rather than written by Claude, who only sorts the 2x2.
- The daily reminder lists everything late when it sends, rather than only what had reached its
  1st, 3rd, 7th or 14th day, so its count is the whole count.
- The Reminders lists go by type rather than by date: Routine for what repeats on set days, Tasks
  for the rest, Read for what is saved to read. Parked loops leave the phone.
- Reminder emails no longer point at the Telegram checklist, which was turned off on 28 December.

### 2026-12-28
- Three lists in Apple Reminders, To-Do, Later and Someday, hold day-to-day to-dos, written and
  ticked by hand, and a sync on the Mac keeps them in step with the vault. It adds open loops,
  follows your ticks, dates and priorities, and asks before changing anything on the lists.
- A loop can carry `priority: high`, `medium` or `low`, from the goal it serves.
- `/deep-check` reviews those lists and the vault together about every two weeks.
- The brief has a `Your list` section: what you finished, and what has sat there.

### 2026-11-10
- The first brief of each month lists the open projects and tasks that have no date, which
  otherwise appeared nowhere: `Now` and `Soon` need a date, and `Don't forget` takes only
  things to read and to buy.

### 2026-11-03
- A loop more than two weeks late gets "next week" and "drop" buttons on the Telegram
  checklist, so the decision the brief's Overdue group asks for takes one tap rather than a
  session. A drop can be undone from the same message. The relay draws both at once; a relay
  not yet updated leaves the drawing to the workflow, a minute later.

### 2026-10-21
- The morning release moves the brief it sends into the inbox, unread. Gmail filed the
  released copy into the archived queued conversation, so it reached only the
  `brief-released` label. Paste the new `scripts/gmail_scheduler/Code.gs` into the Apps
  Script project; the triggers stay as they are.

### 2026-10-14
- Every workflow checks out the vault as it stands when the job starts. By default GitHub
  checks out the commit a run was triggered on, so a checklist tap that waited its turn
  behind another worked from a copy without it, and a quick untick was lost.

### 2026-10-13
- A brief whose evening run Windows delays past the 07:00 release is sent directly, not queued
  for a release that has already happened.
- Scheduled nudges keep to their own part of the day: the morning one not before 05:00, the
  evening one not before 13:00. A run delayed into the wrong part of the day is skipped.
- The staleness line reads `autopilot.log` for when the daily pass last ran, not `log.md` for
  when something last compiled.
- The nightly compile no longer tries to drain Telegram a second time.
- Brief and nudge emails use dark blue in place of green.
- The Telegram relay, an optional Google Apps Script webhook: checklist taps tick at once,
  and every update reaches the vault's GitHub workflow as it is sent, so nothing waits for a
  drain. See `docs/setup.md`, "Instant Telegram: the relay".
- A to-do checklist in Telegram each morning: what is due this week and anything overdue,
  as a numbered list with a button per number. A tap closes that loop, at once with the relay
  and otherwise at the next drain, and a second tap undoes it. No model is involved. See
  `docs/setup.md`, "To-do checklist in Telegram".
- Overlapping checklist taps are safe. Taps run one at a time and each carries the whole
  checklist as it stood, so a tick and an undo seconds apart land in order, and a tap on an
  older checklist never undoes a newer one.
- A compile or brief that fails partway on GitHub commits only its run log. Before, it
  committed `raw/` too, which could mark a source compiled with nothing written from it, and
  any other half-done change stopped the push altogether. Compile now commits what it drained
  from Telegram before it starts.
- The failure email names a fix that works where the run happened: on GitHub a link to the
  run, or how to renew the Claude token. On the laptop the command matches the stage that
  failed, where three of the four had named a flag that does not exist.
- `/ingest-all` pulls the vault before planning, since the jobs on GitHub and the relay commit
  there.
- The scheduled jobs can run as GitHub Actions in the vault repository instead of Windows
  tasks, so nothing waits on the laptop. See `docs/setup.md`, "Running without the laptop".
- `autopilot.py` also runs off Windows, as on a GitHub Actions runner: it finds `claude` on
  PATH and uses the interpreter running it. `BRAIN_DRY_RUN` writes the brief and prints the
  email without draining or sending.

### 2026-09-17
- New install step: `scripts/install_hooks.py`. It registers a pre-commit hook that refuses
  anything staged from `vault/`, any generated export, and any `.env` file.
- `build_doc.py` writes only inside `vault/` unless `--allow-outside-vault` says otherwise.

### 2026-09-14
- `send_brief.py` no longer carries the decide-now subject suffix, removed when the brief
  lost that section.
- `Code.gs` reads `Session.getEffectiveUser()`. Under a time-driven trigger `getActiveUser()`
  can return an empty string, which would release the brief to nobody while reporting success.
- Brief escalations sit under an `### Overdue` group so the entry stays a `####`.

### 2026-09-13
- Brief sections grouped by date. Entries are `####` under `###` date groups.
- Opening paragraph capped at two sentences.
- `Don't forget` restricted to things to read and things to buy.
- Nudges fire on the due date and on days 1, 3, 7 and 14 after it. Due tomorrow dropped.
- Nudges written to the brief's register, enforced on the loop `summary:` field.
- `Findings` section removed.
- Queue tag renamed to `[WEEKLY BRIEF]`.

### 2026-09-08
- Nightly pass compiles sources whose plan touches only `wiki/`, holds the rest. See Triage.
- `/ingest-all` drains Telegram before planning.
- `index.md` generated from `summary:` fields rather than hand-maintained.

### 2026-09-07
- Morning delivery moved to a Gmail Apps Script trigger. Writing depends on the machine,
  arrival does not.
- Brief reports how long since the last compile and how much is waiting.
- `/lint` reports entities and concepts past the promotion threshold with no page.
- `scripts/synthesis.py` counts promotion candidates from `mem/` names and `category:` values.

### 2026-08-31
- Loops carry `title:` and `summary:`. Nudges are built from those fields only.
- Nudges split into 07:00 and 19:30 windows.
- Overdue nudges fire on days 1, 3, 7 and 14 rather than daily.
- Brief dates are absolute. Entries carry a due date, not a capture date.
- Capture rejects labelled credentials.
- Delivery retries, waits for a network, and reports failures.

### 2026-08-30
- Added `/ingest-all`.
- Added the daily due-date check.
- Brief email renders as HTML.

## Docs

| | |
|---|---|
| [`docs/setup.md`](docs/setup.md) | Obsidian, MCP, email, Telegram, scheduling on the laptop or GitHub |
| [`docs/walkthrough.md`](docs/walkthrough.md) | Full setup with a worked example |
| [`docs/decisions.md`](docs/decisions.md) | Every design decision and how it was reached |
| [`docs/architecture-qa.md`](docs/architecture-qa.md) | The questions behind those decisions |
| [`docs/comparison.md`](docs/comparison.md) | Against GBrain, llm-wiki and others |
| [`docs/gbrain-verdict.md`](docs/gbrain-verdict.md) | Why GBrain was not used as the foundation |
| [`docs/writing-style.md`](docs/writing-style.md) | The register used throughout |

## Terminology

| Term | Meaning |
|---|---|
| **vault** | `vault/`, a separate private git repository holding your content |
| **capture** | Recording something without interpreting it |
| **compile** | Reading a captured item and writing pages and loops from it. What `/ingest` does. |
| **source** | One captured item, and the page written from it |
| **loop** | Something you stated and did not resolve, extracted during compilation |
| **held** | A source the daily pass declined to compile without you |
| **surfaced** | How many briefs a loop has appeared in without being acted on |
| **brief** | The periodic report |
| **nudge** | A reminder sent on a loop's due date, and on days 1, 3, 7 and 14 after it |
| **close** | Producing the artifact that finishes a loop, then filing it |
| **unsource** | Removing a source and reversing every change it caused |

## License

MIT. See [`LICENSE`](LICENSE).
