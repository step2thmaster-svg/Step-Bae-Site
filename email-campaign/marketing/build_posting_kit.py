"""Build the Buffer posting kit from posting-calendar-phase1.csv.

Output: ~/Desktop/STEPBAE posting/
    posting-sheet.html                 every post, week by week, with copy buttons per channel
    Week of Nov 23/2026-11-23 Mon - <hook>/
        2026-11-23 <clip>.mp4          hard link to the finished clip (no extra disk space)
        captions.txt                   the same text as the sheet
        FILM.txt                       on posts Step films himself: what to shoot; drop the video here

Run again any time the calendar changes: python3 email-campaign/marketing/build_posting_kit.py
"""
import csv
import datetime as dt
import html
import json
import os
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLIPS = Path.home() / "Movies" / "STEPBAE-WMDA-2016" / "clips"
OUT = Path.home() / "Desktop" / "STEPBAE posting"
THREADS_MAX = 500
TODAY = dt.date.today()


def find_clip(name):
    for day in ("2016 WMDA day 1", "2016 WMDA day 2", "2016 WMDA day 2/more clips (Nov 8)"):
        p = CLIPS / day / name
        if p.exists():
            return p
    hits = [p for p in CLIPS.rglob(name) if "_pre_hosttags" not in p.parts]
    return hits[0] if hits else None


def safe(s):
    return re.sub(r'[/:*?"<>|]', "", s).strip()[:60]


def threads_text(caption):
    """Threads allows 500 characters: hook, the next line if it fits, credit and the link."""
    lines = [l for l in caption.splitlines() if l.strip()]
    body = [l for l in lines if not l.startswith("#")]
    credit = next((l for l in body if l.startswith("Footage:")), "")
    keep = [body[0]] if body else []
    end = [credit, "stepbae.com"] if credit else ["stepbae.com"]
    for extra in body[1:3]:
        if extra.startswith(("Footage:", "New practices:", "See me live")):
            continue
        if len("\n".join(keep + [extra] + end)) <= THREADS_MAX:
            keep.append(extra)
    return "\n".join(keep + end)[:THREADS_MAX]


def channels(platforms):
    p = platforms
    out = []
    if "Instagram" in p:
        out.append("Instagram Reel" + (" + Story" if "Stories" in p else ""))
    if "Threads" in p:
        out.append("Threads")
    if "Facebook" in p:
        out.append("Facebook")
    if "TikTok" in p:
        out.append("TikTok")
    if "YouTube Shorts" in p:
        out.append("YouTube Shorts")
    if "LinkedIn" in p:
        out.append("LinkedIn")
    return out


def main():
    rows = list(csv.DictReader(open(HERE / "posting-calendar-phase1.csv", newline="")))
    if OUT.exists():
        for p in OUT.iterdir():
            if p.is_dir() and p.name.startswith("Week of"):
                # keep anything Step dropped in (filmed videos); only our files are replaced
                for f in p.rglob("*"):
                    if f.is_file() and (f.name in ("captions.txt", "FILM.txt") or f.stat().st_nlink > 1):
                        f.unlink()
    OUT.mkdir(exist_ok=True)

    posts, missing = [], []
    for r in rows:
        if r["slot type"] == "rest" and not r["caption"].strip():
            continue
        d = dt.date.fromisoformat(r["date"])
        monday = d - dt.timedelta(days=d.weekday())
        week = f"Week of {monday:%b} {monday.day}"
        title = r["hook"].strip() or r["slot type"]
        folder = OUT / week / f"{d} {d:%a} - {safe(title)}"
        folder.mkdir(parents=True, exist_ok=True)
        clip = r["clip file"].strip()
        media = ""
        if clip:
            src = find_clip(clip)
            if src:
                dst = folder / f"{d} {clip}"
                os.link(src, dst)
                media = dst.name
            else:
                missing.append(clip)
        film = r["notes"].startswith("FILM") or (not clip and r["slot type"] != "rest")
        cap = r["caption"].strip()
        li = r["LinkedIn caption (LinkedIn rows only)"].strip()
        yt_title = (r["hook"].strip() or title)[:95]
        p = {
            "date": f"{d:%a %b} {d.day}", "iso": r["date"], "week": week, "type": r["slot type"],
            "title": title, "folder": str(folder.relative_to(OUT)), "media": media, "film": film,
            "notes": r["notes"], "channels": channels(r["platforms"]), "tags": r["tags"],
            "heads_up": r["featured-person heads-up"],
            "copy": {"Instagram / Facebook / TikTok caption": cap},
        }
        if "Threads" in p["channels"]:
            p["copy"]["Threads (500 max)"] = threads_text(cap)
        if "YouTube Shorts" in p["channels"]:
            p["copy"]["YouTube title"] = yt_title
            p["copy"]["YouTube description"] = cap
        if "LinkedIn" in p["channels"]:
            p["copy"]["LinkedIn"] = li or cap
        posts.append(p)

        txt = [f"{p['date']} · {title}", f"Channels: {', '.join(p['channels'])}", f"Video: {media or 'FILM: see FILM.txt, drop your video in this folder'}", ""]
        if p["tags"]:
            txt += [f"Tag: {p['tags']}", ""]
        for k, v in p["copy"].items():
            txt += [f"--- {k} ---", v, ""]
        (folder / "captions.txt").write_text("\n".join(txt))
        if film:
            (folder / "FILM.txt").write_text(r["notes"] + "\n\nDrop the finished video in this folder, then schedule it in Buffer.\n")

    page = (HERE / "posting_sheet_template.html").read_text()
    page = page.replace("__POSTS__", json.dumps(posts, ensure_ascii=False).replace("</", "<\\/"))
    page = page.replace("__BUILT__", f"{dt.datetime.now():%b %d, %Y %H:%M}")
    (OUT / "posting-sheet.html").write_text(page)
    print(f"{len(posts)} posts, {sum(bool(p['media']) for p in posts)} with clips ready, "
          f"{sum(p['film'] for p in posts)} to film. Missing clips: {missing or 'none'}")
    print(OUT / "posting-sheet.html")


if __name__ == "__main__":
    main()
