# The WMDA library on YouTube

_Started Nov 24, 2026. Code: `youtube_library.py` (playlists, feed) and `buffer_poster.py` (captions). Both run every morning at 7 am._

## The idea

Every WMDA clip goes to YouTube Shorts (2 a day through Buffer), so YouTube becomes the permanent, searchable library. Every caption sends people to **one place: stepbae.com/watch**. That page shows every clip as a YouTube embed, so plays count for the channel and visitors land next to "Partner With Us".

## What runs automatically

1. **Captions** (when Buffer schedules a post):
   - **YouTube** gets two links: "Footage: Dental Technicians Guild. Full stream: <the Guild's stream at that exact moment>" and "Watch the full WMDA library: <link>". Facebook, LinkedIn and Threads get the same links once they're connected.
   - **TikTok and Instagram** links can't be clicked, so the caption names the places instead: "full stream on their YouTube channel" and "Watch the full WMDA library: stepbae.com/watch (link in bio)".
   - This keeps the promise to Von: every clip links back to the Guild's full video. Day 1 is youtube.com/watch?v=DK9-J9UKqiM and Day 2 is youtube.com/watch?v=Un2GkbiOgFc. Clip times were checked against the Guild's videos, and the lengths match to the second.
2. **The library link switches by itself:**
   - **Before the site push**, it points to the "WMDA 2016: The Full Library" playlist (or the channel until that playlist exists).
   - **The morning after stepbae.com/watch goes live**, new posts use it, and posts already queued in Buffer are re-captioned with it.
3. **Playlists** (after the one-time YouTube connection): each Short goes into "WMDA 2016: The Full Library" and its series playlist:

   | Playlist | Clips |
   |---|---|
   | Porcelain Secrets | 4 |
   | Meet the Competitors | 18 |
   | At the Bench | 26 |
   | The Removable Side | 23 |
   | Live Demos | 7 |
   | Meet Your Hosts | 5 |

   Shorts that posted before the connection get the Guild link added to their description.
4. **The Watch page feed:** the job publishes the clip list to R2 (`library/wmda.js`). stepbae.com/watch reads it, so new clips appear without a site push.

## Watch page (stepbae.com/watch)

- Built and tested locally; **not pushed** (push hold).
- Files: `watch.html`, `src/WatchPage.jsx`, `src/watch.jsx`, plus "Watch" in the header and footer.
- `vercel.json` makes /watch, /terms and /privacy work without ".html".
- Each clip shows its thumbnail and loads YouTube only when tapped, so the page stays fast. Series filters fill in as series get clips.

## Later: monthly full-length compilations

- Once a series is complete, publish one horizontal video (from the 16:9 versions in `horizontal/`).
  - "Porcelain Secrets: the complete series" (after Nov 30).
  - Later: "Meet the Competitors, Vol. 1", "Removable Side, Vol. 1", and so on.
- **Why:**
  - Long videos can carry clickable end screens and cards, which Shorts can't.
  - They rank in YouTube search.
  - They earn watch time.
- **Each one gets:**
  - Chapters (one per clip).
  - Guild credit and stream links in the description.
  - An end screen pointing to the playlist and to stepbae.com/watch.
- **Cadence:** one a month, first week of the month.

## Commands

- `python3 youtube_library.py status`: what's live, which playlists exist, and which library link the captions use.
- `python3 youtube_library.py auth <client_secret.json>`: the one-time YouTube connection.
- `python3 buffer_poster.py install`: after any calendar change. Copies both scripts to `~/stepbae-buffer/app`.
