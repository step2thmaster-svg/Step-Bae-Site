# STEPBAE dentist campaign: new practices, launch Mon Nov 23, 2026 (moved from Nov 17) · offer through Jan 31, 2027

A general introduction, then one theme per email, each with **15% off the first case**. Sent from **info@stepbae.com** (From name: Step Bae).
The design is in `templates.mjs` and the content in `build.mjs`. Run `node email-campaign/build.mjs` to regenerate `emails/`.

| Send | File (in `emails/`) | Theme | Subject A / Subject B | Quote |
|---|---|---|---|---|
| Mon Nov 23 + Tue Nov 24 | `campaign-1-november.html` | New Practice Special (general intro, 15% off the first case) | Your cases deserve more than a production lab / Dr. {{LastName}}, 15% off your first case with STEPBAE | Dr. Bylis |
| Tue Dec 1 + Wed Dec 2 | `campaign-2-posterior.html` | Posterior Special | Posterior crowns that seat the first time / Dr. {{LastName}}, how much chair time goes to adjusting crowns? | Dr. Lim |
| Tue Dec 8 + Wed Dec 9 | `campaign-3-all-on-x.html` | All-on-X Special | All-on-X that doesn't look like plastic / Dr. {{LastName}}, your next full-arch case | Dr. O'Neal |
| Tue Dec 15 + Wed Dec 16 | `campaign-4-wax-up.html` | Diagnostic Wax-up Special | Let your patient see the smile before they say yes / Dr. {{LastName}}, a tool for case acceptance | none |
| Tue Jan 12 | plain text, below | New year reminder | Starting the year with a new lab? | none |
| Tue Jan 26 | plain text, below | Last call | 15% off your first case ends Jan 31 | none |

## Brand templates (for later emails)

| Layout | Sample | Use it for |
|---|---|---|
| `special` | the four campaign emails | Any themed offer |
| `letter` | `template-letter-welcome.html`, `template-letter-warm.html` | Personal notes from Step: warm outreach (Mark), welcome and follow-ups (Concierge) |
| `insights` | `template-insights.html` | A monthly digest of Insights articles |
| `event` | `template-event.html` | Courses, lectures and trade shows |

## Before sending

- [ ] Step approves the drafts
- [x] Mailing address in every footer: 14315 Country Lake Dr, Pineville, NC 28134
- [x] Email authentication: SPF, DKIM and DMARC live on stepbae.com; DKIM signing started in Google Admin (Nov 4)
- [x] Test email from info@stepbae.com shows SPF, DKIM and DMARC PASS (Nov 4)
- [x] Sending is automated by `mailer.py` (Nov 19; GMass dropped). It fills the greeting ("Hi Dr. Jalali," or "Hi there,") and the unsubscribe link (reply "unsubscribe")
- [x] List checked: format and mail servers OK for all 83; NeverBounce estimate under 1% bounce (Nov 19). Bounces are removed automatically by mailer.py
- [x] Test send from info@stepbae.com: all four emails landed in the inbox at step@toothlab.ai (Nov 4)
- [x] Test send of all four, personalised, to step@toothlab.ai from mailer.py (Nov 19)
- [ ] Step checks the tests on phone and desktop, then says go (`python3 email-campaign/mailer.py resume`)

## Automated sending (mailer.py)

Every batch goes to half the list (A or B, about 42 dentists), one email at a time, 25–60 s apart, from info@stepbae.com. launchd runs `mailer.py run` every hour, 8 am to 3 pm on weekdays. The Mac must be on and awake.
Each run first checks the inbox: "unsubscribe" replies and bounces are removed for good, and anyone who replies is taken off the campaign and listed in a report emailed to step@toothlab.ai. If the inbox can't be checked, nothing is sent.
Private files (list, schedule, send log, do-not-email list) are in `~/stepbae-mailer/`, outside the repo. After rebuilding the emails, run `python3 email-campaign/mailer.py install`.
Commands: `status`, `preview`, `test`, `pause`, `resume`.

## Sending tips

- Send the whole list every theme. A dentist who skips the anterior email may be planning an All-on-X case.
- Remove anyone who replies or sends a case, so they don't get the next special.
- Send from info@stepbae.com with "Step Bae" as the From name.
- For cold lists, warm up slowly (20–50 a day at first), and use a separate sending domain if you can.
- Send at 7–8 am local time on Tue–Thu, before patients arrive.
- When someone replies "yes," answer within the hour.

---

## Jan 26 last call (plain text)

**Subject:** 15% off your first case ends Jan 31

Hi Dr. {{LastName}},

Quick note: our 15% off for new practices ends this Saturday, Jan 31.

15% off your first case, whichever you send:
- Anterior crowns and veneers
- Posterior crowns and bridges
- All-on-X
- Diagnostic wax-ups

If you have a case coming up, reply "yes" and we'll set up your account and connect your scanner today.

P.S. Practices that send us cases every month can use our retainer: every $2,500 deposit becomes $2,600 of lab credit.

Step Bae, CDT, DTG
STEPBAE Dental Lab · info@stepbae.com

14315 Country Lake Dr, Pineville, NC 28134 · Unsubscribe: {{UnsubscribeURL}}
