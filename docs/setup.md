# Setup

## 0. Two repositories, one folder

This repository holds the **system**, skills, MCP server, scripts, docs, and is meant to be
shareable. Your **content** lives in `vault/`, which this repo ignores entirely and which is
its own separate private repository.

```
loose-ends/            the system. shareable.
├─ .claude/skills/  mcp/  scripts/  docs/
├─ CLAUDE.md  README.md
├─ .env                  your credentials. gitignored. never leaves this machine.
└─ vault/                YOUR CONTENT. gitignored here; its own private repo.
   └─ raw/ wiki/ loops/ mem/ briefs/  index.md  log.md
```

You open the outer folder in Claude Code, which is where the skills load from, and
everything the skills write goes into `vault/`.

After cloning:

```
python scripts/init_vault.py
cd vault && git init && git add -A && git commit -m "empty vault"
gh repo create my-vault --private --source=. --push
```

Keep that second repo **private**. It holds your goals, your projects, the people you work
with, and everything you have ever captured.

## 1. Open Claude Code in the repository root (required)

```
<wherever you cloned it>
```

Project skills only load when this folder is the working directory, the outer one, not
`vault/`. Opening Claude Code anywhere else gives you no `/capture`, no `/ingest`. Confirm
with `/capture`: if it does not autocomplete, you are in the wrong directory.

Then run `/bootstrap`. It interviews you one question at a time and fills `mem/`. About
twenty minutes; you can stop and resume. Until it runs, every answer is generic.

## 2. Obsidian (optional, recommended)

Obsidian is a **viewer**. Nothing in the pipeline needs it running, and requiring it to run
is what makes most published setups of this pattern fragile.

1. Install from [obsidian.md](https://obsidian.md), free.
2. *Open folder as vault* → the `vault/` subfolder. Not "create new vault".
3. Graph view shows the shape of what you have built, and which pages are orphans.

### Web Clipper: the highest-value fifteen minutes here

The browser extension turns articles, Twitter threads, and PDFs into markdown in one click.
It solves your main capture path with no pipeline code.

1. Install *Obsidian Web Clipper* for your browser.
2. Point its save location at `vault/raw/inbox/`.
3. For image-heavy pages: Obsidian → Settings → Files and links → set *Attachment folder
   path* to `images/`, then bind *Download attachments for current file* to a hotkey
   under Settings → Hotkeys. Clip, press the hotkey, images land locally instead of as URLs
   that rot.

## 3. Run the brief by hand for a few weeks

`/brief` works today. Run it at the end of the week and read what comes out.

Do this before automating anything. You will learn what belongs in the brief, and, more
usefully, what does not, and that is much easier to adjust while you are still running it
yourself. Email delivery is step 5, once you know the thing is worth delivering.

## 4. Reach it from your other projects (recommended)

Without this, the vault is readable only when Claude Code is open in this folder. With it, the
vault is available in every project you work in, so your memory follows you instead of
waiting in a directory.

The MCP server is built and tested. Inside this folder it works already via `.mcp.json`.
To make it available **everywhere**, register it once at user scope:

```
claude mcp add --scope user loose-ends -- "/ABSOLUTE/PATH/TO/loose-ends/.venv/Scripts/python.exe" "/ABSOLUTE/PATH/TO/loose-ends/mcp/server.py"
```

Then from any project: *"search my notes for what I know about reranking"*.

Six tools, all read-mostly:

| Tool | Does |
|---|---|
| `brain_index` | the catalogue, what exists at all |
| `brain_search` | ranked search with matching lines |
| `brain_read` | one page in full |
| `brain_loops` | what is still outstanding |
| `brain_capture` | file something new into the inbox |
| `brain_recent` | last N things that happened |

The only tool that writes is `brain_capture`, and it only ever appends a new file to
`raw/inbox/`. Nothing over MCP can edit or delete anything, so compilation stays inside the
vault where you can see it. Paths are checked against the vault root, so a traversal attempt
is refused rather than served.

If you move the folder, re-run the command above with the new path.

## 5. Email delivery for the brief

Loops and reminders go out by email. Phone capture is Telegram's job (step 6); the two
channels do different things on purpose.

1. Copy `.env.example` to `.env` and fill it in. `.env` is gitignored, never commit it.
2. Gmail needs an **App Password**, not your account password. Go to
   **myaccount.google.com/apppasswords**.

   If it says *"the setting you are looking for is not available for your account"*, you
   need **2-Step Verification** switched on first (Security → 2-Step Verification), then
   the app-passwords page appears. Any SMTP host works if you would rather not use Gmail.
3. Test without sending:

```
.venv\Scripts\python.exe scripts/send_brief.py --dry-run
```

4. Then for real:

```
.venv\Scripts\python.exe scripts/send_brief.py
```

The script sends This Week, built by `week_email.py`, to exactly one address, the one in
`BRAIN_EMAIL_TO`. There is no recipient argument, deliberately: the vault drafts emails to
other people, and no code path exists that could transmit one.

It goes out flagged **high priority**, with the `Importance: High` and `X-Priority` headers
set. The subject is the heading and the counts, so the inbox line matches the page and reads
`Clear the backlog: 3 late, 2 coming up`, or `Nothing due this week`.

Outlook, Apple Mail and Thunderbird show priority flags, but **Gmail largely ignores them**
because its importance markers are algorithmic. If you read mail in Gmail and want these to
stand out reliably, add a filter on *from* your own address and *subject contains* `Brief`,
with the action set to star it or apply a label.

### Make it push you: this is the step that matters

Everything above still requires you to *remember*, which is the exact habit the brief exists
to replace. This is what closes that gap:

```
python scripts/install_schedule.py --day FRI,SUN --time 19:00
```

**Give it the evening before the morning you read the brief.** A morning task on a sleeping
laptop depends on Windows wake timers, which Windows disables on battery, so the run
waits until you next open the machine, possibly hours after it was useful. In the evening the
machine is already awake and online.

That registers five Windows tasks:

| Task | Does | Default |
|---|---|---|
| `SecondBrain-WeeklyBrief` | drains Telegram, writes the brief via `/brief`, mails it tagged for morning release | your chosen days, 19:00 |
| `SecondBrain-BriefCatchup` | the next morning, before the release: recovers a failed run, or folds in overnight material that changes something | the following mornings, 06:00 |
| `SecondBrain-Capture` | drains Telegram into the inbox, and compiles what triage allows | daily, 18:00 |
| `SecondBrain-NudgeMorning` | emails what is due today and what is overdue; silent otherwise | daily, 07:00 |
| `SecondBrain-NudgeEvening` | the same, for loops marked `nudge: evening`; silent otherwise | daily, 19:30 |

Move the last two with `--nudge-morning` and `--nudge-evening`. Everything arrives at 07:00
by default, with the working day still in front of it, because a reminder is only useful at
the hour you can act on it. A loop moves itself to 19:30 with `nudge: evening` in its
frontmatter when its nature disagrees with that, since reading is an evening act whatever the
deadline.

**Each send keeps to its own part of the day.** A scheduled nudge does not go out before 05:00
in the morning or 13:00 in the evening. Windows runs a task the laptop slept through when it
next wakes, so last night's evening run can start at breakfast; sent then, it used up that
day's evening send. A sign-in at four, after an update restart, would otherwise send the
morning one at four. A skipped run records nothing, so the day's own run still goes out.

### Morning delivery: Gmail holds it until 07:00

The evening run exists so the brief is written while the machine is awake. On its own it also
*delivers* in the evening, which puts a Monday brief in your inbox at some point on Sunday
night. Three steps move the arrival to 07:00 without moving the writing, and without needing
the laptop to be on at seven.

Gmail's own Schedule send cannot do this: it exists in the Gmail interface only, and is
exposed neither over SMTP nor through `messages.send` in the Gmail API. Apps Script is the
supported way to have Google send something on a timer.

**1. Tag the message.** Nothing to do, `autopilot.py --weekly` already passes `--queue` to
`send_brief.py`, which puts `[WEEKLY BRIEF]` in the subject and an `X-Brain-Queued` header on
the message. A brief sent by hand is untagged and arrives immediately, as before. So is a
scheduled one that Windows ran too late for the release it was meant for, because the laptop
was asleep at 19:00 and the task ran when it next woke: queued after Monday's release, it
would wait for Saturday's, and the script only looks three days back.

**2. Keep the tagged copy out of the inbox.** In Gmail, create a filter with *subject
contains* `weekly brief`, and tick **Skip the Inbox** and **Never send it to Spam**. Without
this you see the brief twice: once at night and once in the morning.

**3. Release it in the morning.** At [script.google.com](https://script.google.com) create a
project, paste `scripts/gmail_scheduler/Code.gs` into it, and run `setUpTriggers` once from
the editor. It asks for permission to send mail as you, then installs two weekly triggers,
Saturday and Monday at 07:00. Set the project's time zone to your own under Project Settings:
the file `scripts/gmail_scheduler/appsscript.json` carries `Asia/Jakarta`.

Run `testRelease` from the editor to check the wiring rather than waiting for Saturday.

**What the script does.** It searches for the newest message tagged in the last three days,
confirms the `X-Brain-Queued` header so it forwards nothing else, sends it on to you without
the tag, and labels the queued copy `brief-released` so it cannot go twice. It then moves the
released copy into the inbox, unread, because Gmail can file a message you send yourself into
the archived queued conversation, where it would sit under `brief-released` and nowhere else.
Nothing is deleted, and if nothing is queued it does nothing and says so in its log.

**The safeguard still runs, and now it runs first.** The 06:00 catch-up drains Telegram and
asks whether anything that arrived overnight changes what you would do. Because that is an
hour before the release, a revision is **re-queued** rather than sent: Gmail picks the newest
tagged message at 07:00, so you get one corrected brief instead of last night's followed by an
update. If the catch-up runs late, a shut laptop at six, the release has already happened and
a revision arrives as a second email, which is what it always did.

**What this buys.** The brief arrives at seven on your phone whether the laptop is open, shut
or in a bag, because Google does the sending. What it does not cover is the laptop being off
all Friday and Sunday evening, no evening run means nothing queued, and the 06:00 catch-up
then writes and sends directly.

### Running without the laptop: GitHub Actions

Everything above depends on one Windows machine being awake at the right minute. A laptop
that sleeps with the lid shut runs the jobs late, sometimes the next morning, and a day asleep
loses Telegram messages, which Telegram keeps for 24 hours. The same scripts can run on
GitHub's machines instead, as five workflows in the **vault** repository:

| Workflow | Runs | Does |
|---|---|---|
| Compile | daily, 18:07 | drains Telegram and commits what it found, then `autopilot.py --capture`, rebuilds `index.md`, commits |
| Nudges | 06:52 and 19:27 | `autopilot.py --due-check morning` or `evening`; the morning run also sends the checklist |
| Brief | your brief days, 19:03, and 05:33 the morning after | `autopilot.py --weekly`, which queues for the 07:00 release; in the morning `--weekly-catchup` |
| Telegram | each update the relay pushes | `telegram_capture.py --update`, then commits |
| Capture | by hand | `telegram_capture.py --once`, for when the relay is off |

Each job checks out this repository at the root and the vault into `vault/`, the same layout
as on the laptop, and sets `TZ` to your time zone so dates and send windows stay local. The
vault is checked out at `ref: main`, as it stands when the job starts. Without that, GitHub
checks out the commit the run was triggered on, and a run that waited its turn works from a
copy missing whatever the run before it saved.

**Keep the workflows in the private vault repository.** Actions logs in a public repository
are public, and these print note titles and, in a dry run, a whole reminder or brief.

**Secrets**, under the vault repository's Settings > Secrets and variables > Actions:

- the seven `BRAIN_*` settings from `.env`: `gh secret set -f .env --repo you/your-vault`
- `CLAUDE_CODE_OAUTH_TOKEN`, made with `claude setup-token`, so Claude runs on your
  subscription. It lasts a year. Store it from a variable rather than pasting at the prompt,
  which on Windows can save an empty value without complaint:
  `$t = Get-Clipboard`, check `$t.Length`, then `gh secret set CLAUDE_CODE_OAUTH_TOKEN --body $t`

**Run state** that the scripts keep beside themselves on the laptop, `autopilot.log` and
`.last-brief`, lives in the vault's `.state/` and is copied in and out by each job, because a
runner keeps nothing between runs. This Week reads that log to tell whether the nightly run has stopped. `checklist.json`
beside them records the newest tap applied to each checklist.

**The jobs commit to the vault on their own**, with explicit paths and never `mem/`. Compile
and Brief clear whatever the run staged itself, add their own paths, and discard the rest
before pulling, so a stray change can neither ride along nor block the push. A change a job
made to `mem/` dies with the runner.

**A run that fails commits its run log and nothing else.** A compile that fails partway may
already have filed sources out of the inbox without writing their pages, and committing that
would mark them compiled with nothing written from them. Compile commits what it drained from
Telegram before it starts, so a failure cannot lose a message.

**The relay starts them on time.** GitHub's schedule started runs 12 to 22 hours late from
30 November 2026 and dropped some, so the clock moved to the Telegram relay below: `tick()`
runs every five minutes and starts each workflow through `repository_dispatch`, once a day, at
the first tick after its time. A missed tick is made up by the next one, and a job more than
three hours past its time waits for its next day. Each workflow keeps its `schedule:` as the
fallback, and a gate job stops a scheduled run whenever the clock has started a Nudges run in
the last 36 hours, so nothing runs twice, and if the clock stops, GitHub takes over again by
itself. The times are in `CLOCK` in `Code.gs` and in the cron lines; keep the two in step.

**The morning catch-up runs at 05:33.** A runner does not sleep through its slot, but GitHub
can start a scheduled run late, which the send windows and the queue check allow for, and under
heavy load can drop one. The catch-up writes and sends the brief directly when the evening run
did not, and when the evening brief went out it stops within seconds without running Claude. A
run that fails emails you a link to itself, so you can re-run it from the Actions tab once the
cause is fixed.

**Captures made on the laptop reach these jobs only once pushed.** `/capture`, the Web
Clipper, `brain_capture` and a file moved into `raw/inbox/` all write to your local copy of the
vault, which the jobs never see, so commit and push the vault after capturing there. Pull it
before reading or editing for the same reason in reverse, since the jobs and the relay commit
on GitHub. The MCP server reads the local copy, so it is only as current as your last pull.

**Test before switching.** Install the workflows with only `workflow_dispatch`, run each by
hand (Nudges and Brief have a dry-run box that prints instead of sending), then add the
schedules and disable the Windows tasks with `Disable-ScheduledTask`, so nothing runs twice.

### To-do checklist in Telegram

Each morning, with the 06:52 reminder, the bot sends a checklist: every open loop due by
Sunday, overdue ones first, as a numbered list with a small button per number beneath it.
The list sits in the message, left-aligned, because Telegram centres the text on buttons and
offers no way to change it. `scripts/telegram_checklist.py` builds it.

A tap closes that loop exactly as `/close` would record it, moves it to `loops/closed/`, logs
it, and ticks and strikes through that line. With the relay below, the tick appears at once and
the vault follows within a minute or two, and without it the tap waits in Telegram's queue
until the next drain. Tapping the number again reopens the loop, but only a loop the checklist
closed, so one closed by `/close` stays closed.

A loop more than two weeks past its date, the point where the reminder emails stop and the
brief moves it into its Overdue group, gets a second row of buttons: **next week** moves its
date to seven days from today and notes the move in the loop, and **drop** closes it as killed.
A dropped line is crossed out with a ↺ button that undoes the drop, and, as with an untick,
only a drop made from the checklist can be undone there.

- **Overlapping taps are safe.** Taps run one at a time, and each carries the whole checklist
  as it stood, so a tick and an undo seconds apart land in order, and a tap on an older
  checklist never undoes what a newer one ticked. Drops and moves are applied from that picture
  the same way.
- **No model.** Each button carries the loop's file name, so nothing is matched by guessing.
- **Your chat only.** Taps from any other chat are ignored, the same guard capture uses.
- **Only dated open loops.** Undated loops and `loops/dates` stay in the brief and the emails.

Try it by hand with `python scripts/telegram_checklist.py --dry-run`, which prints the
buttons instead of sending them.

### Instant Telegram: the relay

Polling means a checklist tap waits for the next drain, and a day without one loses messages
to Telegram's 24-hour limit. The relay removes both: `scripts/telegram_relay/Code.gs`, a Google
Apps Script web app set as the bot's webhook, so Telegram pushes each update to it as it is
sent.

- **A tap** is answered and ticked in the message at once, redrawn with the same rules as
  `telegram_checklist.py`.
- **Every update**, tap or message, goes on to the vault's `telegram.yml` workflow through
  GitHub's `repository_dispatch`. It runs `telegram_capture.py --update` and commits, usually
  within a minute or two. An update GitHub refuses is kept in the script's properties and
  retried with the next one, and hourly.
- **While the webhook is set**, Telegram refuses `getUpdates`, so `--once` says so and exits,
  which is why the Capture workflow runs only by hand.
- **The clock** in the same script starts Compile, Nudges and Brief at their times, as
  described under "Running without the laptop" above. It uses the same GitHub token.

To set it up:

1. A fine-grained GitHub token with Contents: read and write, on the vault repository only.
   Give it a year, since the default is 30 days, and note the date: once it lapses, taps still
   tick in Telegram, but every update waits in the script until the token is replaced.
2. A new project at script.google.com, with `Code.gs` pasted in.
3. Deploy > New deployment > Web app, executing as you, with access for Anyone. Approve the
   permissions it asks for.
4. Project Settings > Script properties: `TELEGRAM_TOKEN`, `CHAT_ID`, `GITHUB_TOKEN`,
   `GITHUB_REPO` as owner/name, and `WEB_APP_URL`, the deployment's URL.
5. Run `setUpWebhook` once from the editor. It also makes `WEBHOOK_KEY`, the secret part of
   the address Telegram calls, and an hourly trigger that retries anything GitHub refused.
6. Run `setUpClock` once. It adds the five-minute trigger that starts the workflows, and
   leaves any job whose time has already passed today to GitHub. `stopClock` removes it.

**After changing `Code.gs`**, paste it over the old code, save, then Deploy > Manage
deployments > edit (the pencil) > Version: New version > Deploy. The web app keeps its URL, so
the webhook needs nothing. Until then the old relay passes taps it cannot draw to the workflow,
which draws them a minute later; each update carries `relay_rendered` to say which happened.
Triggers run the saved code, not the deployed version, so the clock picks up a change as soon
as it is saved.

`python scripts/telegram_capture.py --webhook-status` says whether it is set, how many updates
wait, and the last delivery error. `--webhook-off`, or `removeWebhook` in the editor, goes back
to draining.

### Your lists in Apple Reminders

Keeps four lists in Apple Reminders, Inbox, Routine, Tasks and Read, in step with the vault. It needs
a Mac signed in to iCloud
with Reminders turned on, and the vault on GitHub, since the sync works in its own copy.

1. `python scripts/reminders_sync.py --dry-run` prints what it would add.
2. `python scripts/reminders_sync.py` makes the lists and adds it. macOS asks once whether
   to allow control of Reminders. Set `BRAIN_REMINDERS_LISTS`, four names with commas between,
   to call them something else.
3. `python scripts/reminders_sync.py --install --push` runs it every 30 minutes while the Mac
   is awake. macOS may ask again, this time for Python.
4. On the iPhone, Settings > Apps > Reminders > Default List > Inbox, so that a new reminder
   lands there unless you choose another list.

`--add "Maths" --repeat mon,thu --time 19:30` puts something on Routine for those days.

**To split Tasks into areas**, such as School and Projects, write `areas.json` in the folder named
below. `scripts/reminders_sync.py` shows its form, under `AREAS`. `--until 2027-02-05` ends a
routine on that day.

Without `--push` it only adds and moves items: your ticks and dates wait, and nothing is saved to
the vault. With it, each change is a commit in the vault, never touching `mem/`.

Its copy of the vault, its record of which reminder is which loop, and `reminders.log` are in
`~/Library/Application Support/loose-ends`. A run that cannot reach GitHub or Reminders changes
nothing, says `stopped:` in the log, and the next one catches up. It also stops when half the
linked reminders vanish at once, which is iCloud not having caught up. `--uninstall` removes the
schedule and leaves the lists alone.

A line that looks like a password or key is left out of the copy in the vault.

### Why a scheduled brief or nudge still arrives

Six layers, each covering a way the previous one fails:

| | Covers |
|---|---|
| runs in the evening, delivers in the morning | a sleeping laptop, where Windows disables wake timers on battery; Gmail releases the queued brief at 07:00 |
| waits up to 10 min for the network | a task that wakes the machine before Wi-Fi associates |
| stops rather than half-running | no network means no work and no way to report it |
| retries each stage | a transient refusal |
| second attempt next morning | the evening having failed for any reason |
| emails the failure | everything else, with the log tail and what to check |

The middle four cover the nudges too, since both run through `autopilot.py`. The first and
last are the brief's alone; a nudge that fails outright is picked up by the next morning's
run, where the item counts as overdue. On GitHub all six apply, the second attempt being the
05:33 catch-up.

The installer also overrides three Windows defaults that work against this: tasks may start
on battery, survive being unplugged, and run a missed occurrence at the next opportunity
rather than skipping it permanently.

Every attempt appends to `autopilot.log`.

### The morning run

It does one of three things:

| Last night | Behaviour |
|---|---|
| failed, nothing queued | full pass, sends **directly**, the release window is minutes away and a `/brief` run can overrun it |
| queued, nothing arrived overnight | drains Telegram, sends nothing; the 07:00 release delivers what was written |
| queued, something arrived | asks whether it changes what you would do; if it does, revises and **re-queues**, so the 07:00 release carries the revision |

A fixed "resend if anything is new" rule would mean a second email most mornings, since
material arrives most evenings. Items sitting uncompiled are explicitly not a reason to
resend, the existing brief already counts them.

`--catchup-time` moves it; `--no-catchup` skips it. Keep it before the Apps Script release
hour, `RELEASE_HOUR` in `autopilot.py` is what decides whether a revision is re-queued or
sent, and it must match the triggers in `Code.gs`.

`--nudge-morning` and `--nudge-evening` move the two nudges; `--no-due-check` skips both.
Neither calls a model, they read the vault and send, so they are fast, but they are not
network-free: sending is the whole job. This file claimed otherwise until 31 August, and the
nudge was scheduled outside the retry path on the strength of that claim, so a laptop that
woke before its Wi-Fi lost the reminder in silence.

All of them run whether or not Claude Code is open. `--cadence` takes `daily`, `weekly`, or
`fortnightly`. Re-run the command any time to change it; `--remove` stops all of them.

`scripts/autopilot.py` is what every task calls. It drives Claude Code headlessly with
`--permission-mode acceptEdits`, so it may write to the vault and nothing else. Every run
appends to `autopilot.log`.

**On this path your laptop has to be on.** These are Windows scheduled tasks, and they do
not run on a machine that is off or asleep. GitHub Actions, above, is the free way around
that.

What they *do* handle, because the installer overrides Windows' laptop-hostile defaults:

| | |
|---|---|
| Laptop asleep at the scheduled time | the run happens **when you next open it** (`StartWhenAvailable`) |
| On battery | runs anyway, Windows blocks this by default |
| You unplug mid-run | keeps going, Windows aborts by default |

So a Friday evening spent away from your desk means nothing is queued, and the brief arrives
whenever the machine next opens, the 06:00 catch-up sends it directly rather than queuing it
for a morning that has already passed. Late, not lost. Once the evening run has happened, the
arrival time no longer depends on the laptop at all. Getting it exactly on time regardless
needs a machine that never sleeps, and GitHub's runners, above, are that machine at no cost.

Check it:  `schtasks /query /tn SecondBrain-WeeklyBrief`
Force it:  `schtasks /run /tn SecondBrain-WeeklyBrief`

## 6. Telegram capture from your phone (optional)

Send things to the brain from anywhere. Telegram queues bot updates for 24 hours, so
**nothing needs to be running when you send**, and the next drain files the backlog into
`raw/inbox/`. With the relay in step 5, "Instant Telegram", each message is filed as you send
it instead.

Telegram rather than WhatsApp on purpose: the bot API is official and free, where every
WhatsApp route either risks your account (Baileys, which is what OpenClaw uses by default)
or needs a $10-15/mo always-on host.

1. Message **@BotFather** on Telegram, send `/newbot`, follow the prompts. Copy the token
   into `.env` as `BRAIN_TELEGRAM_TOKEN`.
2. Send your new bot any message.
3. Find your chat id:

```
.venv\Scripts\python.exe scripts/telegram_capture.py --setup
```

   Put the printed `BRAIN_TELEGRAM_CHAT_ID` into `.env`. Messages from any other chat are
   ignored, without this, anyone who found your bot could write into your vault.
4. Then, until the relay is set up, whenever you sit down:

```
.venv\Scripts\python.exe scripts/telegram_capture.py --once
```

Handles text, links, forwards (the original sender is kept as provenance), photos and PDFs
(downloaded into `raw/`). Voice notes keep the caption and drop the audio, per the earlier
decision to leave transcription out of scope.

`--watch` keeps polling if you want it live while you work.

**It captures only.** Asking questions from your phone needs a model on the other end, which
is the part that needs OpenClaw or an API budget. See the note in `decisions.md`.

## What is automatic and what is not

Worth being precise about, because it is the easiest thing to get wrong:

| Step | Automatic? |
|---|---|
| Telegram message → `raw/inbox/` | **yes**, as you send it with the relay, otherwise at the evening drain and before each brief |
| Web Clipper → `raw/inbox/` | **yes**, the moment you click, into the local copy, which the GitHub jobs see once it is pushed |
| `raw/inbox/` → compiled pages and loops | **partly**, the evening pass compiles what writes only to `wiki/` and holds the rest |
| Writing and emailing the brief | **yes**, on your schedule |
| Due-date reminders and the morning checklist | **yes**, daily |

Capture is automated, and **compilation only partly**, on purpose. The evening pass compiles a
source only when its plan writes to `wiki/` alone, which a regeneration can undo, and holds
anything that would set a date, touch `mem/`, contradict a page or read more than one way,
because a misread there spreads before anyone notices.

The safety net: the weekly brief counts what is sitting uncompiled and tells you, so nothing
can quietly rot in the inbox. If something has been waiting more than two weeks, it says so
directly.

To compile what was held, open Claude Code in this folder and run `/ingest-all`, which pulls
the vault first.

## Daily use

| Command | When |
|---|---|
| `/capture` | anything worth keeping, a link, a PDF, a thought, this conversation |
| `/ingest` | compile one waiting source |
| `/ingest-all` | clear the whole inbox in one pass |
| `/ask` | any question the brain might know |
| `/close` | deal with one open loop, get the drafted email, summary, or next action |
| `/brief` | weekly |
| `/lint` | monthly, or before a brief |
| `/unsource` | a source turned out to be wrong |

## First real session

The six benchmark sources you gave me are the best possible first corpus: you know the
content, so you can judge the output, and they genuinely contradict each other, Karpathy
says an index file is enough, GBrain says you need a vector graph. That contradiction should
surface on the first compile. If it does not, the compiler needs work.

Capture them into `raw/inbox/`, then `/ingest` them one at a time.

## A note on repository size

Binary sources, PDFs and images, are committed alongside the markdown, because provenance
breaks if the original disappears. This is fine at personal scale. If the repo passes a few
hundred megabytes, move binaries to git-lfs rather than gitignoring them; an uncitable
source is worse than a large repo.
