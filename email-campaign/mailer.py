"""STEPBAE campaign mailer: sends the dentist campaign from info@stepbae.com on a schedule.

Private data (the dentist list, send log, do-not-email list) lives OUTSIDE the repo in
~/stepbae-mailer/, because the repo is public. macOS won't let background jobs read the
Desktop, so launchd runs a copy of this script from ~/stepbae-mailer/app/ ("install" refreshes it,
run it again after you rebuild the emails):
    list.csv          Email, LastName, Practice, City, State, Half (A or B)
    schedule.json     which email goes to which half on which date
    sent.csv          every email sent (written by this script)
    suppressed.csv    never email again: unsubscribes, bounces (written by this script; add rows by hand too)
    replied.csv       dentists who replied: no more campaign emails, Step answers them personally
    PAUSED            if this file exists, nothing is sent
    mailer.log        what each run did

The Gmail app password comes from the macOS Keychain (see send_test.py).

Commands:
    python3 mailer.py status            what's sent, what's next, who replied
    python3 mailer.py preview           what would be sent right now (sends nothing)
    python3 mailer.py test [CAMPAIGN]   send one personalised copy of each email (or one) to TEST_TO
    python3 mailer.py run               check the inbox, send any batch that's due, email Step a report
    python3 mailer.py pause | resume
    python3 mailer.py install          copy this script and the campaign emails to ~/stepbae-mailer/app/
launchd runs "run" every hour from 8 am to 3 pm on weekdays; a batch is sent only once.
"""
import csv
import datetime as dt
import email
import email.header
import html
import imaplib
import json
import random
import re
import smtplib
import ssl
import sys
import time
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr
from pathlib import Path

from send_test import SENDER, app_password

HERE = Path(__file__).resolve().parent
DATA = Path.home() / "stepbae-mailer"
TEST_TO = "step@toothlab.ai"
REPORT_TO = "step@toothlab.ai"
UNSUB = "mailto:info@stepbae.com?subject=Unsubscribe"
SEND_HOURS = range(8, 16)          # only start a batch between 8:00 and 15:59 (Mac's local time, Eastern)
GAP = (25, 60)                     # seconds between emails, so it looks like a person sending
CAMPAIGN_START = "18-Nov-2026"     # inbox scan starts here

DEFAULT_SCHEDULE = {
    "batches": [
        {"date": "2026-11-23", "half": "A", "email": "campaign-1-november"},
        {"date": "2026-11-24", "half": "B", "email": "campaign-1-november"},
        {"date": "2026-12-01", "half": "A", "email": "campaign-2-posterior"},
        {"date": "2026-12-02", "half": "B", "email": "campaign-2-posterior"},
        {"date": "2026-12-08", "half": "A", "email": "campaign-3-all-on-x"},
        {"date": "2026-12-09", "half": "B", "email": "campaign-3-all-on-x"},
        {"date": "2026-12-15", "half": "A", "email": "campaign-4-wax-up"},
        {"date": "2026-12-16", "half": "B", "email": "campaign-4-wax-up"},
    ]
}


# ---------- files ----------

def log(msg):
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M}  {msg}"
    print(line)
    with open(DATA / "mailer.log", "a") as f:
        f.write(line + "\n")


def read_csv(name):
    p = DATA / name
    return list(csv.DictReader(open(p, newline=""))) if p.exists() else []


def append_csv(name, row):
    p = DATA / name
    new = not p.exists()
    with open(p, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def schedule():
    p = DATA / "schedule.json"
    if not p.exists():
        p.write_text(json.dumps(DEFAULT_SCHEDULE, indent=2))
    return json.loads(p.read_text())["batches"]


def blocked():
    """Addresses that must not get campaign email: unsubscribed, bounced, or replied."""
    return {r["Email"].lower() for r in read_csv("suppressed.csv") + read_csv("replied.csv")}


def already_sent():
    return {(r["Email"].lower(), r["Campaign"]) for r in read_csv("sent.csv")}


# ---------- building one email ----------

def load_email(name):
    src = (HERE / "emails" / f"{name}.html").read_text(encoding="utf-8")
    subject = re.search(r"Subject A: (.+)", src)[1].strip()
    body = re.sub(r"<!--.*?-->", "", src, flags=re.S)        # drop internal notes from the source
    return subject, body


def personalise(body, person):
    last = person["LastName"].strip()
    greet = f"Hi Dr. {last}," if last else "Hi there,"
    body = body.replace("Hi Dr. {{LastName}},", greet)
    body = body.replace("{{LastName}}", last or "Doctor")
    body = body.replace("{{UnsubscribeURL}}", UNSUB)
    assert "{{" not in body and "[[" not in body, "unfilled merge tag or placeholder"
    return body


def as_text(body):
    t = re.sub(r"(?is)<(style|head)[^>]*>.*?</\1>", "", body)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</tr>|</h\d>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = "\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in t.splitlines())
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return t + "\n\nTo unsubscribe, reply with \"unsubscribe\"."


def message(to, subject, body):
    m = EmailMessage()
    m["From"] = f"Step Bae <{SENDER}>"
    m["To"] = to
    m["Subject"] = subject
    m["Date"] = formatdate(localtime=True)
    m["Message-ID"] = make_msgid(domain="stepbae.com")
    m["List-Unsubscribe"] = f"<{UNSUB}>"
    m.set_content(as_text(body))
    m.add_alternative(body, subtype="html")
    return m


def smtp():
    s = smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context())
    s.login(SENDER, app_password())
    return s


# ---------- inbox: replies, unsubscribes, bounces ----------

UNSUB_WORDS = re.compile(r"\b(unsubscribe|remove me|take me off|stop emailing|do not (email|contact)|opt.?out)\b", re.I)


def body_text(msg):
    parts = msg.walk() if msg.is_multipart() else [msg]
    out = []
    for p in parts:
        if p.get_content_type() in ("text/plain", "message/delivery-status", "text/rfc822-headers"):
            try:
                out.append(p.get_payload(decode=True).decode(p.get_content_charset() or "utf-8", "replace"))
            except Exception:
                out.append(str(p.get_payload()))
    return "\n".join(out)


def check_inbox(people):
    """Record new unsubscribes, bounces and replies. Returns lists of new events for the report."""
    addrs = {p["Email"].lower(): p for p in people}
    seen = {r["Email"].lower() for r in read_csv("suppressed.csv")} | {r["Email"].lower() for r in read_csv("replied.csv")}
    events = {"unsubscribed": [], "bounced": [], "replied": []}
    im = imaplib.IMAP4_SSL("imap.gmail.com")
    im.login(SENDER, app_password())
    im.select("INBOX", readonly=True)
    _, ids = im.search(None, f'(SINCE "{CAMPAIGN_START}")')
    for i in ids[0].split():
        _, d = im.fetch(i, "(BODY.PEEK[])")
        msg = email.message_from_bytes(d[0][1])
        frm = parseaddr(msg.get("From", ""))[1].lower()
        subj = str(email.header.make_header(email.header.decode_header(msg.get("Subject", ""))))
        text = body_text(msg)
        if frm.startswith(("mailer-daemon", "postmaster")) or "delivery status notification" in subj.lower():
            for a in addrs:
                if a in text.lower() and a not in seen:
                    append_csv("suppressed.csv", {"Email": a, "Reason": "bounced", "Date": f"{dt.date.today()}"})
                    seen.add(a); events["bounced"].append(a)
            continue
        if frm in addrs and frm not in seen:
            first = "\n".join(l for l in text.splitlines() if not l.startswith(">"))[:600]
            if UNSUB_WORDS.search(subj) or UNSUB_WORDS.search(first[:300]):
                append_csv("suppressed.csv", {"Email": frm, "Reason": "unsubscribed", "Date": f"{dt.date.today()}"})
                events["unsubscribed"].append(frm)
            else:
                append_csv("replied.csv", {"Email": frm, "Name": addrs[frm]["LastName"], "Practice": addrs[frm]["Practice"],
                                           "Date": f"{dt.date.today()}", "Subject": subj})
                snippet = " ".join(first.split())[:240]
                events["replied"].append(f"{frm} ({addrs[frm]['Practice']}): \"{subj}\" {snippet}")
            seen.add(frm)
    im.logout()
    return events


# ---------- the run ----------

def due_batches(today):
    sent = already_sent()
    people = read_csv("list.csv")
    out = []
    for b in schedule():
        if dt.date.fromisoformat(b["date"]) > today:
            continue
        todo = [p for p in people if p["Half"] == b["half"] and (p["Email"].lower(), b["email"]) not in sent]
        if todo:
            out.append((b, todo))
    return out


def run(dry=False):
    now = dt.datetime.now()
    people = read_csv("list.csv")
    events = {"unsubscribed": [], "bounced": [], "replied": []}
    if not dry:
        try:
            events = check_inbox(people)
        except Exception as e:
            log(f"inbox check failed: {e}")
            if not dry:
                return                      # never send blind: unsubscribes must be honoured first
    for k, v in events.items():
        for e in v:
            log(f"{k}: {e}")

    sent_now = []
    if dry:
        batches = due_batches(dt.date(2100, 1, 1))     # preview the next batch, whatever its date
        if not batches:
            print("nothing left to send"); return
        b, todo = batches[0]
        stop = blocked()
        todo = [p for p in todo if p["Email"].lower() not in stop]
        subject, _ = load_email(b["email"])
        print(f"next: {b['email']} (half {b['half']}, {b['date']}) to {len(todo)}: {subject}")
        for p in todo:
            print("  ", p["Email"], "|", f"Hi Dr. {p['LastName']}," if p["LastName"] else "Hi there,")
        print("PAUSED: nothing will send until resume" if (DATA / "PAUSED").exists() else "active")
        return
    if (DATA / "PAUSED").exists():
        log("paused: nothing sent")
    elif now.weekday() >= 5 or now.hour not in SEND_HOURS:
        log("outside sending hours: nothing sent")
    else:
        stop = blocked()
        batches = due_batches(now.date())
        if batches:
            b, todo = batches[0]                 # one batch per run, oldest first
            todo = [p for p in todo if p["Email"].lower() not in stop]
            subject, body = load_email(b["email"])
            s = smtp()
            for n, p in enumerate(todo):
                if (DATA / "PAUSED").exists():
                    log("paused mid-batch"); break
                m = message(p["Email"], subject, personalise(body, p))
                try:
                    s.send_message(m)
                except smtplib.SMTPServerDisconnected:
                    s = smtp(); s.send_message(m)
                except smtplib.SMTPRecipientsRefused as e:
                    append_csv("suppressed.csv", {"Email": p["Email"], "Reason": f"refused {e}", "Date": f"{now.date()}"})
                    continue
                append_csv("sent.csv", {"Email": p["Email"], "Campaign": b["email"], "Half": b["half"],
                                        "Sent": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "MessageID": m["Message-ID"]})
                sent_now.append(p["Email"])
                if n < len(todo) - 1:
                    time.sleep(random.uniform(*GAP))
            s.quit()
            log(f"sent {b['email']} half {b['half']} to {len(sent_now)}")
    if sent_now or any(events.values()):
        report(sent_now, events)


def next_up():
    sent = already_sent()
    people = read_csv("list.csv")
    for b in schedule():
        n = sum(1 for p in people if p["Half"] == b["half"] and (p["Email"].lower(), b["email"]) not in sent)
        if n:
            return f"{b['email']} to half {b['half']} ({n} dentists) on {b['date']}"
    return "nothing: every scheduled email has gone out"


def report(sent_now, events):
    lines = [f"Sent just now: {len(sent_now)}"]
    if events["replied"]:
        lines += ["", "REPLIES (answer these personally; they get no more campaign emails):"] + [f"- {r}" for r in events["replied"]]
    if events["unsubscribed"]:
        lines += ["", "Unsubscribed (removed from every future email):"] + [f"- {r}" for r in events["unsubscribed"]]
    if events["bounced"]:
        lines += ["", "Bounced (bad address, removed):"] + [f"- {r}" for r in events["bounced"]]
    lines += ["", f"Total sent so far: {len(read_csv('sent.csv'))} · Next: {next_up()}",
              "", "Pause everything: python3 email-campaign/mailer.py pause"]
    m = EmailMessage()
    m["From"] = f"STEPBAE mailer <{SENDER}>"
    m["To"] = REPORT_TO
    tag = "reply" if events["replied"] else "update"
    m["Subject"] = f"Campaign {tag}: {len(sent_now)} sent, {len(events['replied'])} replies"
    m["Date"] = formatdate(localtime=True)
    m.set_content("\n".join(lines))
    with smtp() as s:
        s.send_message(m)


def status():
    sent = read_csv("sent.csv")
    by = {}
    for r in sent:
        by[r["Campaign"]] = by.get(r["Campaign"], 0) + 1
    print("PAUSED" if (DATA / "PAUSED").exists() else "active")
    print(f"list: {len(read_csv('list.csv'))} · sent: {len(sent)} {by or ''}")
    print(f"replied: {len(read_csv('replied.csv'))} · unsubscribed/bounced: {len(read_csv('suppressed.csv'))}")
    for r in read_csv("replied.csv"):
        print(f"  reply: {r['Email']} ({r['Practice']}) {r['Date']}: {r['Subject']}")
    print("next:", next_up())


def test(only=None):
    s = smtp()
    for b in dict.fromkeys(x["email"] for x in schedule()):
        if only and only not in b:
            continue
        subject, body = load_email(b)
        for p in ({"LastName": "Bae"}, {"LastName": ""}) if b == "campaign-1-november" else ({"LastName": "Bae"},):
            s.send_message(message(TEST_TO, f"[TEST] {subject}", personalise(body, p)))
            print(f"test sent to {TEST_TO}: {subject} ({'Dr. ' + p['LastName'] if p['LastName'] else 'Hi there'})")
    s.quit()


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "run":
        run()
    elif cmd == "preview":
        run(dry=True)
    elif cmd == "test":
        test(sys.argv[2] if len(sys.argv) > 2 else None)
    elif cmd == "install":
        import shutil
        app = DATA / "app"; (app / "emails").mkdir(parents=True, exist_ok=True)
        for f in ("mailer.py", "send_test.py"):
            shutil.copy2(HERE / f, app / f)
        for f in (HERE / "emails").glob("campaign-*.html"):
            shutil.copy2(f, app / "emails" / f.name)
        print("installed to", app)
    elif cmd == "pause":
        (DATA / "PAUSED").touch(); print("paused")
    elif cmd == "resume":
        (DATA / "PAUSED").unlink(missing_ok=True); print("resumed")
    else:
        status()
