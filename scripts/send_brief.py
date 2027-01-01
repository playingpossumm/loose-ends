"""Send This Week, the twice-weekly email, to exactly one address: yourself.

week_email.py builds it from the vault. This file only sends it.

THE IMPORTANT PROPERTY OF THIS FILE
-----------------------------------
There is no recipient parameter. Not in the function signature, not on the command line,
not anywhere. The destination is read once from BRAIN_EMAIL_TO and nothing can override it.

That is deliberate. The vault drafts emails to other people (see /close), and the rule is
that those are handed to you, never transmitted. Once a system holds SMTP credentials, an
instruction saying "don't send to third parties" is only a suggestion — a confused or
compromised agent can ignore prose. It cannot ignore a missing code path.

So: this module can reach exactly one mailbox, and it is yours.

Usage:
    python scripts/send_brief.py --dry-run    # print what would be sent
    python scripts/send_brief.py              # send it now
    python scripts/send_brief.py --queue      # send it tagged, for morning release

--queue tags the subject so a Gmail filter can keep the message out of the inbox until an
Apps Script trigger releases it in the morning. See docs/setup.md, "Morning delivery".
"""

from __future__ import annotations

import argparse
import os
import smtplib
import sys
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path

import week_email

ROOT = Path(__file__).resolve().parent.parent
VAULT = Path(os.environ.get("BRAIN_VAULT", ROOT / "vault")).resolve()

REQUIRED = ("BRAIN_SMTP_HOST", "BRAIN_SMTP_USER", "BRAIN_SMTP_PASS", "BRAIN_EMAIL_TO")

# Subject tag for a queued brief. A Gmail filter matches this text and archives the message;
# the Apps Script trigger searches for it, strips it, and sends the brief on in the morning.
# It is matched as a literal string on both sides, so changing it means changing three
# things together: this constant, QUEUE_TAG and SEARCH in scripts/gmail_scheduler/Code.gs,
# and the Gmail filter itself. Change one of the three and the brief is queued, archived,
# and never released.
QUEUE_TAG = "[WEEKLY BRIEF]"

# When Gmail releases a queued email. The same hour as RELEASE_HOUR in autopilot.py.
RELEASE_HOUR = 7


def load_env() -> dict[str, str]:
    """Read .env from the repo root — config lives with the system, not the content."""
    env = dict(os.environ)
    envfile = ROOT / ".env"
    if envfile.is_file():
        for line in envfile.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env.setdefault(k.strip(), v.strip().strip("'\""))
    return env


def arrives(queue: bool, now: datetime) -> date:
    """The day it lands in the inbox, which is the day its dates are counted from."""
    return now.date() + timedelta(days=1) if queue and now.hour >= RELEASE_HOUR else now.date()


def build(day: date, to: str, sender: str, queue: bool = False) -> EmailMessage:
    subject, text, page = week_email.build(day)

    msg = EmailMessage()
    msg["Subject"] = f"{QUEUE_TAG} {subject}" if queue else subject
    msg["From"] = sender
    msg["To"] = to  # the only assignment to this header in the codebase

    if queue:
        # Belt and braces: the tag in the subject is what Gmail's filter can match, and this
        # header is what the Apps Script checks before it forwards anything on.
        msg["X-Brain-Queued"] = "1"

    # Flagged high: it is one of the two emails the system sends, and is there to be acted on.
    # Outlook, Apple Mail and Thunderbird show this; Gmail mostly goes by its own markers.
    msg["Importance"] = "High"
    msg["X-Priority"] = "1 (Highest)"

    msg.set_content(text)
    msg.add_alternative(page, subtype="html")
    return msg


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="print the message instead of sending")
    ap.add_argument("--queue", action="store_true",
                    help="tag the subject so Gmail holds it for morning release")
    args = ap.parse_args()

    env = load_env()
    missing = [k for k in REQUIRED if not env.get(k)]
    if missing:
        sys.exit(
            "Missing config: "
            + ", ".join(missing)
            + f"\nCopy {ROOT / '.env.example'} to .env and fill it in."
        )

    day = arrives(args.queue, datetime.now())
    msg = build(day, to=env["BRAIN_EMAIL_TO"], sender=env["BRAIN_SMTP_USER"], queue=args.queue)

    if args.dry_run:
        print(f"--- would send This Week for {day} to {env['BRAIN_EMAIL_TO']}")
        print(f"--- via {env['BRAIN_SMTP_HOST']}:{env.get('BRAIN_SMTP_PORT', '587')}\n")
        print(f"Subject: {msg['Subject']}\n\n{msg.get_body(('plain',)).get_content()}")
        return

    port = int(env.get("BRAIN_SMTP_PORT", "587"))
    with smtplib.SMTP(env["BRAIN_SMTP_HOST"], port, timeout=30) as s:
        s.starttls()
        s.login(env["BRAIN_SMTP_USER"], env["BRAIN_SMTP_PASS"])
        s.send_message(msg)
    if args.queue:
        print(f"Queued This Week, {day}, for {env['BRAIN_EMAIL_TO']} — releases in the morning")
    else:
        print(f"Sent This Week, {day}, to {env['BRAIN_EMAIL_TO']}")


if __name__ == "__main__":
    main()
