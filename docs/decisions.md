# Decisions log

Answers to `architecture-qa.md`, round 1. Open items marked **OPEN**.

## Locked

| # | Decision |
|---|---|
| A1 | Personal database of things + information, **and acting on it**. Core examples: an intent stated but never followed through ("wanted to learn this, shared a PDF, never read it"), and a fact that implies an action ("friend's birthday → calendar event"). |
| A2 | Both daily-use and portfolio, but **does not need to be as defensible as `rag-project`**. Lowers the eval bar. |
| A3 | Broad scope, but **not a daily task manager**. |
| A4 | Single user, permanently. |
| B1 | Own notes, LLM transcripts, Twitter saves, PDFs. |
| B2 | **No existing corpus.** Volume unknown. Domain is side jobs and hobbies, with some main-job overlap. |
| B3 | Start empty, compile forward. |
| B4 | Images are first-class, **and must remain auditable**, a task or summary derived from an image must trace back to that image. |
| C5 | Voice notes: no. |
| D5 | Frontmatter looks fine; **add category and owning folder**. Details deferred. |
| E1 | **Weekly** cadence, not daily. |
| E3 | Idempotent, but a repeat encounter **implies the information is important**, treat re-ingest as a salience signal, not just a no-op. |
| E5 | Human writes wiki pages rarely. |
| F1 | Delegated. |
| H1 | **`rag-project` is not reused. This project is independent.** |
| I2 | Entity types: papers, tools, concepts, projects, people. |
| M2 | **No** compiled-vs-RAG benchmark. Not the point of this project. |

## Derived from the above

- **B2 + H1 settle section H.** No existing corpus, hobby-scale volume, no `rag-project` reuse
  → `index.md` + grep is sufficient for a long time. No embeddings, no vector store,
  no graph database in v1. Retrieval stays behind one interface so it can be swapped
  when (if) volume justifies it.
- **A2 + M2 settle section M.** Eval drops from a research harness to a lightweight
  operational check. See M1 candidates below.
- **A1 changes the core object model.** Neither A1 example is a knowledge query. Both are
  *open loops*, something stated that never resolved. See `loops/` below.

## The reframe

The central object is not a wiki page. It is a **loop**: an intent, commitment, or dated
fact extracted from captured material, carrying a status, tracked to closure.

```
raw/     immutable captures, content-hashed
wiki/    entities, concepts, sources — the substrate
loops/   intents, commitments, dates — the acting layer
mem/     profile, goals, projects, people, rules — self knowledge
```

The wiki is the substrate; **the weekly brief is the product.** All six benchmark sources
treat the wiki as the deliverable and the brief as a nice-to-have. For A1's use case that
is backwards.

**Why this is not the task manager A3 rules out:** you never enter a task. The system
*infers* loops from material captured for other reasons, and you react weekly. If it ever
requires deliberate task entry, it has become the thing A3 excluded.

## M1: candidate claims (pick one headline)

| Claim | Measurable how | Cost to measure |
|---|---|---|
| **Nudge precision**, of loops surfaced, how many were worth surfacing | one click per item, weekly | ~nil |
| Loop recall, of intents actually expressed, how many were caught | hand-label one month of raw | moderate |
| Citation validity, every claim traces to a real source locator | fully automated | nil |
| Link integrity / orphan rate | fully automated | nil |

*Recommended: **nudge precision** as the headline, citation validity as an automated guard.*

## P3: abandonment conditions

Kill or rethink if any of these hold:

1. Nothing enters `raw/` for three consecutive weeks, capture friction is fatal
   regardless of how good the compiler is.
2. Weekly brief precision drops below ~30%, an ignored brief is worse than no brief.
3. You start maintaining the wiki by hand. The compiler has failed and you have rebuilt
   the filing cabinet.
4. Cost exceeds the N1 ceiling without proportional value.

## GBrain: verdict: **no**

See `docs/gbrain-verdict.md`.

## Locked: round 2

| # | Decision |
|---|---|
| Scope | **Both** surfaces: "what do I know about X" (wiki query) *and* "what did I say I'd do" (loop nudging). Neither is subordinate. Synthesised answers with citations move into v1. |
| Cost | **Claude Code subscription**, not the API. ~$0 marginal for compilation and briefs. |
| Vault | One folder, subfolders inside. Tree below. |
| Brief | **Pushed** to the user, not left in a file to be found. |
| Nudges | Open loops **re-surface every week**. See escalation note below. |
| C1 | WhatsApp as **both** capture inbox and query surface. |
| L | **No confidentiality constraint**, all material is the user's own to keep. Simplifies section L considerably. |

## Vault layout

```
brain/                    ← the vault. one folder, opened in Obsidian.
├─ CLAUDE.md              ← thin index, points at mem/
├─ index.md               ← catalogue of every wiki page
├─ log.md                 ← append-only chronological record
│
├─ raw/                   ← immutable. never edited after landing.
│  ├─ inbox/              ← THE single landing zone. every capture door drops here.
│  ├─ articles/  pdfs/  images/  transcripts/  notes/
│
├─ wiki/                  ← LLM-owned. answers "what do I know about X"
│  ├─ sources/            ← one page per raw item
│  ├─ entities/           ← people, tools, papers, projects
│  ├─ concepts/
│  └─ synthesis/          ← filed answers to your own questions
│
├─ loops/                 ← the acting layer. answers "what did I say I'd do"
│  ├─ open/  closed/
│  └─ dates/              ← birthdays, deadlines, recurring
│
├─ mem/                   ← human-authoritative. compiler proposes, never writes.
│  └─ profile.md  goals.md  projects.md  people.md  rules.md
│
└─ briefs/                ← one file per week, archived
```

## Capture: one landing zone, many doors

Everything lands in `raw/inbox/`. The compiler watches one place; the number of ways
material gets there is unlimited and can grow without touching the pipeline.

| Door | For | Status |
|---|---|---|
| Drag-and-drop into `raw/inbox/` | anything on the laptop | works day one, zero setup |
| Obsidian Web Clipper | Twitter saves, articles | best value per minute of setup |
| `/capture` in Claude Code | LLM transcripts, mid-session thoughts | free, and nothing else builds this |
| OneDrive-synced `raw/inbox/` | phone capture | **sync the inbox subfolder only**, never the vault root, OneDrive and `.git` conflict badly |
| WhatsApp → OpenClaw | phone, lowest friction | needs an always-on host. See conflict below |

## Unresolved conflict: always-on

Subscription-only and WhatsApp are in tension. Compilation and brief *generation* run fine
on the subscription (interactively, or as a scheduled Claude Code routine). But WhatsApp as
a live capture inbox and query surface needs OpenClaw running 24/7, a closed laptop means
a dead assistant. That requires a small VPS (~$5/mo), a Pi, or an always-on desktop.

Everything else on the list runs at ~$0. WhatsApp is the only item that does not.

## Nudge escalation

"Every week, forever" as stated has a failure mode that is also abandonment condition #2: a
loop ignored twelve weeks running trains you to skim past the whole brief. Proposed
refinement. It does return every week, but after 4 unacknowledged appearances it is
promoted to a **decide-now** block at the top of the brief: kill it, schedule it, or
demote it to someday. Still weekly, with a forcing function.

## Locked: round 3

| # | Decision |
|---|---|
| Calendar | **Advise only.** The brief says the event does not exist; you make it. No OAuth write scope. |
| WhatsApp | **Deferred.** Revisit once the system is in daily use and the ~$5/mo always-on host is earned. |
| Nudge escalation | **Accepted**, weekly return, promoted to a decide-now block after 4 unacknowledged appearances. |
| OneDrive inbox sync | **Dropped.** No phone capture in v1. Capture is laptop-only: drag-drop, Web Clipper, `/capture`. |
| Brief delivery | Scheduled Claude Code routine → **email**. The only push channel needing no always-on host. |

Nothing open. Specification is closed. See [`../README.md`](../README.md).

## Locked: round 4 (tooling)

| # | Decision |
|---|---|
| **D4 reversed** | **Repo and vault are the same folder.** The original split (private vault, shareable code) assumed a confidentiality boundary that round 2 removed. The repo is already private, single-user, all material the user's own. Merging them means skills load automatically on opening the folder, everything is versioned together, and the Windows skill-copy problem never arises. |
| Skills location | `.claude/skills/` inside the repo. Project-scoped, version-controlled, no install step. |
| Third-party llm-wiki plugins | **Not installed.** Same reasoning as the GBrain verdict, they implement the generic pattern and would fight the `loops/` layer, the two-store split, and decompilation. |
| Built-in skills used | `schedule` (weekly brief), `update-config` (permissions and hooks), `code-review` / `simplify` (once there is code). |
| Installed user skills | All 17 are design/animation packs. **None relevant.** No action. |

Written this round: `CLAUDE.md` (the vault schema, build step 1), `.claude/skills/capture`
(step 2), `.claude/skills/ingest` (step 4). Remaining skills, `/brief`, `/ask`, `/lint`,
`/unsource`, are written at their build steps, not speculatively.

## Locked: round 5 (the offering, corrected)

Loops were promoted to the spine of the project on the strength of two examples in A1. That
was an over-read. **Correction: the offering is the memory layer itself, and it is all four
of these at once**, none subordinate:

1. **Never start from zero**, any session, project, or agent already knows you.
2. **One archive you can interrogate**, everything scattered, consolidated, citable.
3. **Reachable from anywhere**, not locked in one folder or one tool.
4. **It compounds**, connections form across time.

Loops remain wanted, as a **capability of** the memory rather than the reason for it.

### Consequence: the MCP server moves from last to next

Pillar 3 was scheduled at step 10 and treated as roughly equivalent to WhatsApp. That
conflated two very different things:

| Reach | Needs | Cost | Was | Now |
|---|---|---|---|---|
| Any agent or project on this laptop | MCP server, local, on demand | free | step 10 | **step 10, next up** |
| Phone, away from the laptop | OpenClaw on an always-on host | ~$5/mo | step 10 | step 11, still deferred |

Most of pillar 3's value is in the first row and costs nothing. A vault reachable only when
Claude Code is open in its own folder is a folder, not a memory layer, which means the
current state fails pillar 3 outright, and pillars 1 and 2 partially (the memory cannot
reach you while you work in your other projects).

Rewritten this round: README spine, `docs/comparison.md` positioning.

## Locked: round 6 (the differentiator)

**"Never start from zero" is dropped as a separate pillar.** It overlapped with the archive
pillar, from the user's side, "knows who I am" and "knows what I read" are one thing. Merged
into **one memory you can interrogate**, which now explicitly covers `mem/` as well as
`wiki/`.

**Replaced by: it closes loops.** Not just noticing what you said you would do, arriving
with the work already started.

| Loop | Artifact produced |
|---|---|
| owes someone an email | the drafted message, in the user's voice, vault context included |
| a date or deadline | event details ready to paste |
| something unread | a summary, so they can decide if they still care |
| an undecided decision | options plus what the vault knows about each |

This is the sharpest line against the field. Every benchmark system ends at *telling you*.
GBrain will say Alice owes you a security review; it will not write the follow-up.

### Hard boundary: drafts only

Nothing is sent. Nothing is written to a calendar. Nothing is posted. The system produces
the artifact and hands it over.

**Enforced by holding no credentials that could do otherwise**, not by an instruction in a
skill file. This follows the "keys, not prompts" rule from source #2 and keeps the earlier
scope decisions intact (A3: no task management; calendar: advise only).

### Four pillars, final

1. One memory you can interrogate
2. Reachable from anywhere
3. It compounds
4. **It closes loops** ← the differentiator

Added this round: `.claude/skills/close`. Updated: `/brief` now produces closing artifacts
for every decide-now item, and drafts are exempt from the ten-line cap.

## Locked: round 7 (reach)

**MCP server built**, `mcp/server.py`, Python 3.12, `mcp==2.0.0`. Note the SDK renamed
`FastMCP` to `MCPServer` in 2.0; code is written against the installed API, not the older
pattern found in most tutorials.

Six tools: `brain_index`, `brain_search`, `brain_read`, `brain_loops`, `brain_capture`,
`brain_recent`. Verified end to end over stdio, initialize handshake, `tools/list`,
`tools/call`.

**Design choices:**

- **Data access only, no synthesis.** The server returns pages and snippets; the calling
  agent does the reasoning. This is what keeps it useful to Claude Code, a CLI, or anything
  else that speaks MCP, rather than binding the vault to one client.
- **Retrieval is Python, not ripgrep.** No external binary dependency; scoring weights a
  filename match 12x a body hit, since a page named for a term is usually *about* it.
- **`raw/` searched last.** The wiki is compiled understanding; raw is the fallback.
- **Write surface is one tool.** `brain_capture` appends to `raw/inbox/`. Nothing over MCP
  edits or deletes, compilation stays inside the vault under supervision.
- **Path traversal refused**, not sanitised. Tested.

Project scope works via `.mcp.json`; user scope needs one `claude mcp add` command, in
`docs/setup.md`. Build step 10 done; WhatsApp is now step 11 and covers only phone reach.

## Locked: round 8 (channel split)

**Email and WhatsApp do different jobs.** Previously both were vaguely "reach"; now split by
what each medium is actually good at:

| Channel | Job |
|---|---|
| **Email** | loops, reminders, the weekly brief, and the drafted artifacts that close them |
| **WhatsApp** | capture on the move, and quick retrieval, "what do I know about X" |

Rationale: email is asynchronous and archival. A nudge sits in the inbox until dealt with,
and a drafted email lands in the one place you would send it from. WhatsApp is synchronous
and conversational, right for *save this* and quick lookups, wrong for a weekly brief that
the next message buries.

This reverses the round-7 suggestion of scheduled-routine + push notification. Push is
ephemeral; a nudge that vanishes is not a nudge.

### The credential problem, and the fix

Email means SMTP, which means the project holds its first secret, threatening the property
that made "drafts only" self-enforcing rather than a promise.

**`scripts/send_brief.py` has no recipient parameter.** Destination comes from
`BRAIN_EMAIL_TO` and cannot be overridden; `--to` is an argparse error. Verified. Drafts for
third parties remain non-transmissible because no code path sends to an arbitrary address.

`.env` is gitignored; `.env.example` documents the fields. Gmail requires an App Password.

Built this round: `scripts/send_brief.py`, `.env.example`. Tested: missing-config path,
dry-run render, and redirection refusal.

## Locked: round 9 (Telegram over WhatsApp)

**WhatsApp is dropped as the phone channel. Telegram replaces it.**

Investigated properly rather than assumed:

| | WhatsApp | Telegram |
|---|---|---|
| API | Baileys, unofficial, reverse-engineered | official Bot API |
| Ban risk | real and unpredictable, even for personal use | none |
| OpenClaw's default | Baileys (Cloud API only a feature request) | official |
| Offline queue | 14 days, linked-device session expires | 24 hours |
| Cost to run properly | $10-15/mo VPS | free |

The decisive finding: **OpenClaw uses Baileys by default**, so adopting OpenClaw does not
avoid the ban risk, it ships it. Correcting an earlier estimate: a VPS is $7-24/mo, not
~$5, and OpenClaw wants 2 vCPU / 4 GB.

**Capture is deferred, and that is the whole trick.** Telegram queues bot updates for 24h,
so nothing needs to be running when you send. `scripts/telegram_capture.py --once` drains
the backlog whenever you next open the laptop. No host, no subscription, no risk.

**Security:** only `BRAIN_TELEGRAM_CHAT_ID` is accepted. Anyone can find a bot; without the
check, anyone could write to the vault.

**Stdlib only**, `urllib`, no `requests`. A script that runs unattended should not break
when a dependency does.

### Deliberately not built: query from phone

Answering a question needs a model on the other end. The subscription lives in Claude Code
and cannot be driven by a polling script, so query-from-phone means either an API budget or
OpenClaw bridging to a local agent. Both were deferred. Capture is the higher-value half and
is now free; revisit query once there is evidence of reaching for it.

Built this round: `scripts/telegram_capture.py`. Tested: text, links, forwards with
provenance, photos, PDFs, voice-note fallback, empty messages, filename collisions.

### Added 2026-10-13: acting from the phone, without a model

A to-do checklist, `scripts/telegram_checklist.py`: the open loops due this week as a
numbered list, a button per number, and a tap closes that loop. It stays inside this round's limits. Nothing answers in real
time: the tap is applied at the next drain, so polling still suffices and no server is
needed. Nothing interprets either: the button carries the loop's file name, so the act is
exact and needs no model, which is what kept query-from-phone out. The same chat-id check
applies. Email was rejected for this: an email cannot hold a tick, a link would need a web
service behind it, and mail scanners follow links on their own.

### Revised 2026-10-13: Telegram pushes, through a relay

Polling was chosen because it needs no host. The checklist changed its cost: a tap that does
nothing for up to an hour reads as broken, and a laptop asleep through its drain had already
lost messages to the 24-hour limit. The relay, `scripts/telegram_relay/Code.gs`, is a Google
Apps Script web app: free, on the account the 07:00 release already uses, so it adds no
host, subscription or server to keep up. It holds the bot token and a GitHub token scoped to
the vault, answers taps, and passes every update to GitHub; compiling still happens there.
Removing the webhook restores draining at once.

### Added 2026-11-03: a way out for what is stuck

A loop more than two weeks late gets "next week" and "drop" buttons on the checklist. By then
the reminder emails had stopped and the brief asked, every time, to drop it, set a new date or
do it now, with no way to answer but a session: by 3 November the masters had been asked that
in 18 briefs. The answer now takes one tap, and needs no model, since each button names its loop.

| Option | Rejected because |
|---|---|
| Keep emailing weekly after day 14 | repeats the question without a way to answer it, which is what trains a channel to be ignored |
| Escalate undated reading after six briefs | offered at the same time and not chosen |
| **Buttons on the checklist** | **chosen** |

"Next week" means seven days from the tap, not from the old date, which would still be late. A
drop is undone only if the checklist made it, the same rule as an untick, and both are applied
from the whole picture a tap carries, so overlapping taps stay safe.

## Locked: round 10 (morning delivery)

**The brief is written on Friday and Sunday evening and delivered at 07:00 on Saturday and
Monday.** Writing and delivery were one act until now, so the evening run put a Monday brief
in the inbox on Sunday night. On 2026-09-06 that arrived at 23:55, because the laptop was shut
at 19:00 and Windows ran the missed task at next startup.

**Gmail's Schedule send cannot be used.** It exists in the Gmail interface only. SMTP has no
scheduling, and `messages.send` in the Gmail API takes no delivery time. Apps Script is
Google's supported route to sending on a timer.

| Option | Rejected because |
|---|---|
| Send from the laptop at 07:00 instead | moves the failure rather than removing it, a shut laptop at seven delays the mail to whenever it opens |
| Resend, Mailgun or SendGrid `send_at` | a third party holds the brief in transit, and it needs an account, an API key and a verified sender |
| **Queue in Gmail, release with Apps Script** | **chosen** |

**How it works.** `send_brief.py --queue` tags the subject `[WEEKLY BRIEF]` and sets an
`X-Brain-Queued` header. A Gmail filter archives anything with that tag, so the night-time
copy is never seen. `scripts/gmail_scheduler/Code.gs` runs on Google's servers at 07:00 on
Saturday and Monday, finds the newest tagged message from the last three days, checks the
header, sends it on without the tag, and labels the queued copy `brief-released` so it cannot
go twice.

**What it buys and what it does not.** Arrival no longer depends on the laptop: Google
delivers whether the machine is open, shut or in a bag. Writing still does, no evening run
means nothing queued, and the 08:00 catch-up then sends directly rather than queuing for a
morning that has passed. That is the correct fallback, since a brief nobody queued is better
late than absent.

**The header is a guard, not decoration.** The subject tag is what Gmail's filter can match;
the header is what stops the script forwarding anything else that happens to carry the words.

**Nothing is deleted.** A released brief is labelled, not trashed, and the label is also the
mechanism preventing a second send.

Built this round: `scripts/gmail_scheduler/Code.gs`, `scripts/gmail_scheduler/appsscript.json`,
`--queue` in `scripts/send_brief.py`, and `weekly(queue=...)` in `scripts/autopilot.py`.

### Addendum: the morning check runs before the release

Queuing moved delivery to 07:00 but left the overnight-changes check at 08:00, which put the
safeguard *after* the thing it was meant to guard. A revision would then arrive as a second
email rather than as a better first one.

**The catch-up moves to 06:00**, and `refresh()` re-queues instead of sending when it runs
before `RELEASE_HOUR`. Gmail releases the newest tagged message, so a revision written at six
is the one delivered at seven and only one email arrives. `Code.gs` labels every tagged thread
it matched rather than only the one it sent, so the superseded copy cannot resurface.

**Three fallbacks are unchanged.** A catch-up that runs late finds the brief already released
and sends the revision as a second email. A catch-up that finds nothing queued, the evening
never ran, writes and sends directly, because a `/brief` run can overrun the hour. And a
laptop shut at six neither wakes nor blocks the release: the brief written last night still
goes out at seven.

### Addendum: runs Windows delays

The laptop sleeps with the lid shut and hibernates two hours later, and Windows runs a task it
slept through when it next wakes, sometimes the next morning. Sometimes it starts the task
during a momentary wake and freezes it until the lid opens. Three things assumed a task runs
at its own hour, and between 3 and 13 October each failed once.

**A late evening brief is sent, not queued.** Sunday 4 October's run started on Monday at
08:54, after Monday's release, and queued a brief that was never delivered: the Gmail script
looks three days back and the next release was Saturday. `weekly()` now queues only while the
next release is between 30 minutes and 13 hours away, decided after writing.

**A nudge outside its part of the day is skipped.** An evening run that started at 08:59 used
up that day's evening send; a sign-in at 04:03 after an update restart sent the morning one at
four. Morning sends start at 05:00 and evening ones at 13:00, the split the file already used,
low enough that no sensible `--nudge-evening` falls before it. A skipped run writes nothing, so
the day's own run still goes out. What is given up: a reminder whose day was slept through
entirely is not sent late. The brief still carries it, and a reminder that arrives the next
morning about the night before is the noise the two windows exist to avoid.

**Staleness is judged by whether the pass ran, not whether it compiled.** An empty inbox writes
nothing to `log.md`, so the 11 October brief reported a pass that had run every day as possibly
stopped.

### Addendum: the schedule moves to GitHub Actions

Added 2026-10-13. The jobs run as workflows in the private vault repository rather than as
Windows tasks, which stay installed but disabled. A laptop sleeping through its slot caused
every failure in the addendum above, and a runner does not sleep. Claude Code runs there on
the owner's subscription through `CLAUDE_CODE_OAUTH_TOKEN`, a one-year token made by `claude
setup-token`, so no API key or bill is added, and GitHub's free minutes cover the load.

| Option | Rejected because |
|---|---|
| Claude Code routines in Anthropic's cloud | they reach a private repository through Anthropic's GitHub app, which here belonged to a separate account that had to stay as it was |
| An always-on host | $7-24/mo, which this project avoids |
| **GitHub Actions in the vault repository** | **chosen** |

The workflows live in the vault repository, never the public one, because Actions logs in a
public repository are public and a dry run prints a whole brief. They commit to the vault on
their own and never stage `mem/`.

**The morning catch-up stays, at 05:33.** A runner does not sleep, but GitHub drops a scheduled
run now and then under load, and a dropped Friday run would otherwise mean no brief that
weekend. Under the relay it only ever does that one job: its revision step counts what the
drain brings in overnight, and the drain finds nothing now that messages arrive as they are
sent, so overnight material no longer revises a brief. That is a known gap.

**What a run commits.** Only the paths it names, and after a failure only its run log. The
first version committed `raw/` after a failure too, so a compile that failed partway could mark
sources compiled with no page written from them, and any half-done change left beside the
commit made `git pull --rebase` refuse, so the push failed and took the run log with it. A test
against a throwaway repository found both before either happened.

**Which commit a run sees.** The vault is checked out at `ref: main`, as it stands when the job
starts. By default GitHub checks out the commit the run was triggered on. On 14 October a tick
and an untick two seconds apart ran one after the other as intended, but both started from the
commit before the tick, so the untick found nothing to undo and its push then conflicted. One
at a time is only half of serialising runs; the other half is each one starting from where the
last left off.

### Revised 2026-12-04: the relay keeps the clock

From 30 November GitHub started scheduled runs 12 to 22 hours late, against 1 to 7 hours in
October, and dropped three in four days: a morning reminder arrived at 19:22, an evening one
the next morning, and the 3 December morning reminder and checklist never came. Every run
still succeeded, so nothing reported it. The workflows are now started by a five-minute tick in
the Telegram relay, which already holds a GitHub token able to send `repository_dispatch`.

| Option | Rejected because |
|---|---|
| Keep GitHub's schedule | the lateness now costs reminders, which was the condition set on 13 October for moving |
| One Apps Script trigger per job | each fires within 15 minutes either side of its time and is gone if missed; five triggers to keep in step |
| `workflow_dispatch` from Apps Script | needs Actions: write on the token, so a new token, for nothing `repository_dispatch` cannot do |
| **A five-minute tick in the relay** | **chosen** |

**GitHub's schedule stays as the fallback.** On GitHub the nudges cannot tell a second send
from a first, since `.last-nudge` does not survive the runner, so two schedulers would mean
every reminder twice. A gate job stops a scheduled run while the clock has started a Nudges run
in the last 36 hours. Nudges is the heartbeat because it runs twice a day; the brief's own runs
are days apart. The shared `vault-write` lock moved from the workflow onto the job, so a
scheduled run that stands down neither holds it nor takes the place of a run waiting for it.

## Locked: round 11 (lists written by hand)

**Added 2026-12-28. Day-to-day to-dos live in Apple Reminders, and the vault syncs with them.**
A3 ruled out a daily task manager, and the vault still is not one: an errand never becomes a
loop. But the errands were being kept in a separate notes app, where nothing here could see
them, and notes sent to the Telegram bot waited about 30 hours for a session before they became
anything. The user asked for a list that works with no AI, which AI can also add to.

| Option | Rejected because |
|---|---|
| A list in the Telegram bot | a chat answers back, and what was wanted is a page to write on |
| Google Tasks, synced from Apps Script | needs no laptop, but adds an app and gives synced items no time of day |
| A silent LINE chat | nothing to tick, and AI could not add to it |
| **Apple Reminders, synced from the Mac** | **chosen** |

**It adds, and asks before anything else.** The user's rule: AI may add to the list, and must ask
before it replaces or overrides. So the sync has no path that changes, ticks or removes a
reminder without a key passed to `--approve`. A change made by hand in Reminders is the user's
own act, and the vault follows it.

**The laptop is back in the path, for the sync alone.** Alerts come from the phone, and the list
works with the Mac shut. What waits is the vault hearing of a tick, and new items arriving.

**Three lists, by timeline, with priority as a mark.** To-Do, Later and Someday, chosen the same
day over a single list that held only the next three weeks. Priority is Reminders' own mark
rather than more lists, since an item has both a date and a priority and can sit on only one
list. The sync moves the items it added as their dates come nearer, which is what lists by
timeline mean; one written or moved by hand stays put.

**It bends "nothing is written to a calendar", from round 6.** The system now writes to one app of
the user's, three lists in it, and still sends nothing to anyone else.

### Revised 2027-01-01: lists by type

Routine, Tasks and Read replace To-Do, Later and Someday. Splitting by date hid what the items
were: study that repeats every week had nowhere to go, and a parked idea sat on the phone beside
work. Reminders sorts by date itself, in Today and Scheduled, so the lists say what a thing is
instead. Of the alternatives, a 2x2 as four lists asks for a decision at each item written, and
one list with sections cannot be sorted from outside Reminders.

Repeats go through EventKit, since Reminders' own scripting cannot set them. Parked loops stay in
the vault. The Telegram checklist is not coming back: the relay remains for the clock.

### Added 2027-01-01: the email is built, not written

Claude wrote the whole brief until now, dates and arithmetic included, in prose the user found
heavy. `week_email.py` builds the email instead and Claude sorts the 2x2, which is the one part
that needs judgement. The days are right for the morning it arrives, the look is the same every
time, and it goes out with Claude off. What is given up is prose: an opening written for the week,
and a reason beside each held source. Headings are neutral and name no task, at the user's word. The routine shows sessions done and
missed over four weeks rather than which day each falls on, which the user already knows.

### Added 2027-01-01: an Inbox, and a day to digest it

Quick notes lost their way in when the Telegram bot went. They now go into an Inbox list in
Reminders, unsorted, and `/deep-check` goes through them with the user on Sunday. The nightly
compile is not given them: in 73 runs to December it filed none of the phone notes by itself, since
most of them needed an answer, and the user wanted time to digest them rather than to have them
filed. So writing one down takes seconds, and deciding what it is waits for the day set aside.

### Added 2027-01-01: Tasks in areas

Tasks can be split into lists by area of life. The first split, by date, failed because it was not
aimed at anything the user thinks in, and not because there were several lists. The areas are set
in a file on the Mac rather than in this repository, since what someone files their life under is
theirs. The copy in the vault keeps them all under Tasks, so the emails and `/brief` read one list
of work and need to know nothing of them.
