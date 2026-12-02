"""Post the WMDA clips to Buffer automatically, from posting-calendar-phase1.csv (and -slot2.csv).
Each morning it also re-captions the queue if the library link changed, and runs youtube_library.sync
(playlists, the Guild links on YouTube, the stepbae.com/watch feed).

How it works
    install   builds ~/stepbae-buffer/posts.json from the calendar, uploads every clip that
              posts need to Cloudflare R2 (Buffer only takes a public link, not a file),
              copies this script to ~/stepbae-buffer/app and installs a launchd job.
              Run it again after any calendar change.
    run       (launchd, every morning at 7 am) schedules every post due in the next
              DAYS_AHEAD days that isn't scheduled yet. It needs only posts.json, R2 links
              and the Buffer API, so it never reads the Desktop (launchd can't).
    plan      dry run: shows what would be scheduled, sends nothing.
    status    what's scheduled, what's waiting, what failed.
    channels  lists the channels connected in Buffer.

Secrets live in Keychain, never in this file:
    stepbae-buffer-api   Buffer API key           (account "buffer")
    stepbae-r2           R2 secret access key     (account = R2 access key ID)
Non-secret R2 settings live in ~/stepbae-buffer/r2.json:
    {"account_id": "...", "bucket": "...", "public_url": "https://pub-....r2.dev"}

Posts without a finished clip (the ones Step films) are skipped and listed in status.
"""
import csv
import datetime as dt
import hashlib
import hmac
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

DATA = Path.home() / "stepbae-buffer"
STATE = DATA / "scheduled.json"
POSTS = DATA / "posts.json"
LOG = DATA / "buffer.log"
API = "https://api.buffer.com"
ORG = "6aff847eec5a90c17580fe28"
DAYS_AHEAD = 2            # Buffer's free plan holds 10 queued posts per channel. Instagram gets 2 Reels + 1 Story a day,
                          # so today plus 2 days ahead is at most 9 waiting
SLOT_TIMES = {1: (12, 0), 2: (18, 0)}   # local time (Mac's time zone)
# YouTube gives Buffer's free plan 2 Shorts per rolling 24 hours; noon + 6 pm every day sits on that edge and
# some 6 pm posts failed ("daily posting limit"). From YT_MANUAL_START Buffer posts only the noon Short and Step
# uploads the 6 pm one himself in YouTube (listed with copy-ready title and description on the posting kit page).
YT_MANUAL_START = "2026-12-02"
YT_MANUAL = {"2026-11-28-he-scares-me.mp4", "2026-11-30-learn-from-nature.mp4"}   # failed in Buffer, posted by hand


def yt_manual(p):
    return p["id"] in YT_MANUAL or (p["slot"] == 2 and p["date"] >= YT_MANUAL_START)

YT_CATEGORY = "27"        # Education
# every Instagram Reel also goes to the Story, this many minutes later, so Step can add it to the WMDA highlight
# (Instagram lets no app add to highlights). Story keys in scheduled.json end in "|instagram_story".
IG_STORY_AFTER = 30
COVER_FRAME = {"instagram", "tiktok"}   # where Buffer can choose the cover frame (thumbnailOffset)
# Step didn't post Mon Nov 23: that clip posts Tue Nov 24 as slot 1, Nov 24's own clip as slot 2.
MOVES = {"2026-11-23": ("2026-11-24", 1), "2026-11-24": ("2026-11-24", 2)}

HERE = Path(__file__).resolve().parent
CALENDAR = HERE / "posting-calendar-phase1.csv"
CALENDAR2 = HERE / "posting-calendar-slot2.csv"   # second daily clip, 6 pm (TikTok, YouTube, Facebook)
LAUNCHD = Path.home() / "Library/LaunchAgents/com.stepbae.buffer.plist"


def log(msg):
    DATA.mkdir(exist_ok=True)
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M}  {msg}"
    print(line)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def keychain(service, account=False):
    args = ["security", "find-generic-password", "-s", service]
    out = subprocess.run(args + ([] if account else ["-w"]), capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"Keychain item '{service}' not found")
    if not account:
        return out.stdout.strip()
    for line in out.stdout.splitlines():
        if '"acct"' in line:
            return line.split("=", 1)[1].strip().strip('"')


# ---------- Buffer ----------

def gql(query, variables=None):
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    req = urllib.request.Request(API, body, {
        "Authorization": "Bearer " + keychain("stepbae-buffer-api"),
        "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read()[:300]!r}")
    if d.get("errors"):
        raise RuntimeError(json.dumps(d["errors"])[:400])
    return d["data"]


def buffer_channels():
    q = "query($o: OrganizationId!){ channels(input:{organizationId:$o}){ id name service isDisconnected } }"
    return [c for c in gql(q, {"o": ORG})["channels"] if not c["isDisconnected"]]


CREATE = """mutation($i: CreatePostInput!){ createPost(input:$i){
  ... on PostActionSuccess { post { id dueAt } }
  ... on MutationError { message } } }"""


CREDIT = "Footage: Dental Technicians Guild"


# TikTok gets these plain words in place of the hashtags (Step, Nov 27); a tag missing here is just dropped
TT_WORDS = {"dentaltechnician": "dental technician", "dentallab": "dental lab", "ceramist": "dental ceramist",
            "dentist": "dentist", "removable": "removable prosthetics", "porcelain": "dental porcelain",
            "denturetech": "denture technician", "dentures": "dentures", "labtips": "dental lab tips",
            "shadematching": "shade matching", "cosmeticdentistry": "cosmetic dentistry", "veneers": "veneers",
            "layering": "porcelain layering", "digitaldentistry": "digital dentistry", "waxup": "wax-up",
            "intraoralscanner": "intraoral scanner", "zirconia": "zirconia", "mastertechnician": "master technician",
            "composite": "composite", "dentaltech": "dental tech", "VITA": "VITA shade guide", "implants": "dental implants",
            "emax": "e.max", "glaze": "glaze", "digitaldentures": "digital dentures", "occlusion": "occlusion",
            "esthetics": "dental esthetics", "polishing": "polishing", "articulator": "articulator",
            "dentaleducation": "dental education", "CADCAM": "CAD/CAM", "restorativedentistry": "restorative dentistry",
            "dentalphotography": "dental photography", "iTero": "iTero", "dentistry": "dentistry",
            "dentallabowner": "dental lab owner", "LMTLabDay": "LMT Lab Day", "WMDA": "dental competition"}


def caption_for(post, svc, lib_url):
    """The post's text for one channel, with the Guild credit linking its full stream (our promise to the
    Guild) and the WMDA library link. Links only click on YouTube, Facebook, LinkedIn and Threads; on
    TikTok and Instagram the line names the place instead."""
    text = {"threads": post["threads"], "linkedin": post["linkedin"]}.get(svc, post["caption"])
    guild = post.get("guild_url")
    if not guild:
        return text
    if svc in ("tiktok", "instagram"):
        # no @ before stepbae: Instagram and TikTok would link it to their own (someone else's) @stepbae
        if "stepbae.com" in lib_url:
            lib_line = "Watch the full WMDA library: stepbae.com/watch" + (" (link in bio)" if svc == "instagram" else "")
        else:
            lib_line = "Watch the full WMDA library on YouTube: search stepbae"
        lines = [f"{CREDIT} (full stream on their YouTube channel)", lib_line]
    elif svc == "threads":
        lines = [f"{CREDIT}. Full stream: {guild}", f"Full WMDA library: {lib_url}"]
        text = "\n".join(l for l in text.splitlines() if l.strip() != "stepbae.com")
    else:
        lines = [f"{CREDIT}. Full stream: {guild}", f"Watch the full WMDA library: {lib_url}"]
    rows = text.splitlines()
    at = next((n for n, l in enumerate(rows) if l.startswith(CREDIT)), None)
    if at is None:   # no credit line (LinkedIn's own text): add before the hashtags
        at = next((n for n, l in enumerate(rows) if l.startswith("#")), len(rows))
        rows[at:at] = lines
    else:
        rows[at:at + 1] = lines
    out = "\n".join(rows)
    if svc == "tiktok":   # Step, Nov 27: no hashtags on TikTok; plain search words instead (TikTok search reads them)
        words = [TT_WORDS[t] for t in re.findall(r"#(\w+)", out) if TT_WORDS.get(t)]
        words = list(dict.fromkeys(words))[:5]
        out = re.sub(r"[ \t]*#\w+", "", out)
        out = re.sub(r"\n{3,}", "\n\n", "\n".join(l.rstrip() for l in out.splitlines())).strip()
        if words:
            out += "\n" + " · ".join(words)
    if svc == "threads" and len(out) > 500:
        out = out.replace(f"\nFull WMDA library: {lib_url}", "")
    return out if svc != "threads" or len(out) <= 500 else text


def create_post(channel, post, due, lib_url, story=False):
    svc = channel["service"]
    i = {"channelId": channel["id"], "schedulingType": "automatic", "mode": "customScheduled",
         "dueAt": due.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
         "assets": video_asset(post, "story" if story else svc)}
    if svc == "youtube":
        clean = lambda s: s.replace("<", "").replace(">", "")
        i["text"] = clean(caption_for(post, svc, lib_url))[:5000]
        i["metadata"] = {"youtube": {"title": clean(post["yt_title"])[:100], "categoryId": YT_CATEGORY,
                                     "type": "short", "madeForKids": False, "privacy": "public"}}
    elif svc == "instagram" and story:
        i["text"] = post["hook"]   # stories show no caption; this only labels it in Buffer
        i["metadata"] = {"instagram": {"type": "story", "shouldShareToFeed": False}}
    elif svc == "instagram":
        i["text"] = caption_for(post, svc, lib_url)[:2200]
        i["metadata"] = {"instagram": {"type": "reel", "shouldShareToFeed": True}}
    elif svc == "tiktok":
        i["text"] = caption_for(post, svc, lib_url)[:2200]
    elif svc == "threads":
        i["text"] = caption_for(post, svc, lib_url)[:500]
    elif svc == "linkedin":
        i["text"] = caption_for(post, svc, lib_url)[:3000]
    else:  # facebook and anything else
        i["text"] = caption_for(post, svc, lib_url)
    r = gql(CREATE, {"i": i})["createPost"]
    if "post" not in r:
        raise RuntimeError(r.get("message", "createPost failed"))
    return r["post"]["id"]


EDIT = """mutation($i: EditPostInput!){ editPost(input:$i){
  ... on PostActionSuccess { post { id } }
  ... on MutationError { message } } }"""


CAPTION_V = 5   # bump when caption_for changes, so queued posts get the new wording


def lib_key(lib_url):
    return f"{lib_url}#c{CAPTION_V}"


def refresh_queued(posts, state, chans, lib_url, now, dry=False):
    """Posts already waiting in Buffer get the current caption (Guild link, library link). Runs every
    morning, so the day the Watch page goes live, the queue switches its link to stepbae.com/watch."""
    by_id = {p["id"]: p for p in posts}
    svc_chan = {c["service"]: c for c in chans}
    changed = 0
    for k, v in state.items():
        pid, svc = k.rsplit("|", 1)
        if not v.get("buffer_id") or v.get("lib") == lib_key(lib_url) or pid not in by_id or svc not in svc_chan:
            continue
        if dt.datetime.fromisoformat(v["due"]) < now + dt.timedelta(minutes=20):
            continue   # already posted, or about to
        text = caption_for(by_id[pid], svc, lib_url)
        if dry:
            print(f"would re-caption {k}")
            continue
        i = {"id": v["buffer_id"], "text": text.replace("<", "").replace(">", "") if svc == "youtube" else text}
        try:
            r = gql(EDIT, {"i": i})["editPost"]
            if "post" not in r:
                raise RuntimeError(r.get("message", "editPost failed"))
            v["lib"] = lib_key(lib_url)
            changed += 1
        except Exception as e:
            log(f"FAILED re-caption {k}: {e}")
        save_state(state)
    if changed:
        log(f"re-captioned {changed} queued posts (library link: {lib_url})")


def wants(service, platforms):
    return {"instagram": "Instagram", "youtube": "YouTube Shorts", "tiktok": "TikTok",
            "facebook": "Facebook", "threads": "Threads", "linkedin": "LinkedIn"}.get(service, "?") in platforms


# ---------- R2 (S3 API, signed with SigV4; no boto3 needed) ----------

def r2_conf():
    p = DATA / "r2.json"
    if not p.exists():
        sys.exit(f"Missing {p}: needs account_id, bucket, public_url")
    return json.loads(p.read_text())


def r2_put(path, key):
    with open(path, "rb") as f:
        return _r2_put(f, path.stat().st_size, key, "video/mp4")


def r2_put_bytes(body, key, content_type, cache_control=None):
    return _r2_put(body, len(body), key, content_type, cache_control)


def _r2_put(body, size, key, content_type, cache_control=None):
    c = r2_conf()
    access = keychain("stepbae-r2", account=True)
    secret = keychain("stepbae-r2")
    host = f"{c['account_id']}.r2.cloudflarestorage.com"
    uri = f"/{c['bucket']}/" + urllib.parse.quote(key)
    now = dt.datetime.now(dt.timezone.utc)
    amz, day = now.strftime("%Y%m%dT%H%M%SZ"), now.strftime("%Y%m%d")
    headers = {"host": host, "x-amz-content-sha256": "UNSIGNED-PAYLOAD", "x-amz-date": amz,
               "content-type": content_type}
    if cache_control:
        headers["cache-control"] = cache_control
    signed = ";".join(sorted(headers))
    canon = "\n".join(["PUT", uri, "", *[f"{k}:{headers[k]}" for k in sorted(headers)], "", signed,
                       "UNSIGNED-PAYLOAD"])
    scope = f"{day}/auto/s3/aws4_request"
    sts = "\n".join(["AWS4-HMAC-SHA256", amz, scope, hashlib.sha256(canon.encode()).hexdigest()])
    k = ("AWS4" + secret).encode()
    for part in (day, "auto", "s3", "aws4_request"):
        k = hmac.new(k, part.encode(), hashlib.sha256).digest()
    sig = hmac.new(k, sts.encode(), hashlib.sha256).hexdigest()
    headers["authorization"] = (f"AWS4-HMAC-SHA256 Credential={access}/{scope}, "
                                f"SignedHeaders={signed}, Signature={sig}")
    headers["content-length"] = str(size)
    conn = http.client.HTTPSConnection(host, timeout=600)
    conn.request("PUT", uri, body=body, headers=headers)
    resp = conn.getresponse()
    answer = resp.read()
    if resp.status != 200:
        raise RuntimeError(f"R2 upload {key}: HTTP {resp.status} {answer[:300]!r}")
    return c["public_url"].rstrip("/") + "/" + urllib.parse.quote(key)


def public_ok(url, size):
    # Cloudflare blocks Python's default User-Agent on r2.dev, so identify as curl
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "curl/8.7.1"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200 and int(r.headers.get("Content-Length", -1)) == size
    except Exception:
        return False


# ---------- building posts.json ----------

def build_posts():
    sys.path.insert(0, str(HERE))
    from build_posting_kit import find_clip, threads_text
    from youtube_library import clip_meta
    meta = clip_meta()
    out = []
    rows = [(r, False) for r in csv.DictReader(open(CALENDAR, newline=""))]
    if CALENDAR2.exists():
        rows += [(r, True) for r in csv.DictReader(open(CALENDAR2, newline=""))]
    for r, second in rows:
        clip = r["clip file"].strip()
        if r["slot type"] == "rest" and not r["caption"].strip():
            continue
        date, slot = (r["date"], 2) if second else MOVES.get(r["date"], (r["date"], 1))
        cap = r["caption"].strip()
        src = find_clip(clip) if clip else None
        out.append({
            "id": f"{r['date']}-{clip or 'film'}", "date": date, "slot": slot,
            "hook": r["hook"].strip(), "platforms": r["platforms"], "clip": clip,
            "src": str(src) if src else "", "caption": cap, "threads": threads_text(cap),
            "yt_title": (r["hook"].strip() or cap.splitlines()[0])[:95],
            "linkedin": r["LinkedIn caption (LinkedIn rows only)"].strip() or cap,
            **({k: meta[clip][k] for k in ("playlist", "day", "t", "guild_url")} if clip in meta else {}),
        })
        if clip and src and clip not in meta:
            print(f"note: {clip} has no source time in the clip sheets, so no Guild link")
    return out


def add_covers(posts):
    """Each clip gets its designed cover as its first 0.2 s (covers.py), and the cover frame points at it. Covered
    clips are kept in ~/stepbae-buffer/covered/ and only remade when the clip, its hook, its series or the design
    version changes. If a cover fails, the post keeps the plain clip."""
    import covers
    from youtube_library import clip_meta
    meta = clip_meta()
    out_dir = DATA / "covered"
    out_dir.mkdir(exist_ok=True)
    index_file = out_dir / "index.json"
    index = load(index_file, {})
    todo = sorted((p for p in posts if p["src"]), key=lambda p: (p["date"], p["slot"]))   # soonest first
    for n, p in enumerate(todo, 1):
        src = Path(p["src"])
        series = meta.get(p["clip"], {}).get("series")
        sig = f"v{covers.VERSION}|{p['hook']}|{series}|{src.stat().st_size}"
        out = out_dir / p["clip"]
        if index.get(p["clip"]) != sig or not out.exists():
            print(f"[{n}/{len(todo)}] cover for {p['clip']}…", flush=True)
            try:
                cover, _ = covers.render(p["clip"], p["hook"], series, src)
                covers.make_video(src, cover, out)
                index[p["clip"]] = sig
                index_file.write_text(json.dumps(index, indent=1))
            except Exception as e:
                print(f"  cover failed, keeping the plain clip: {str(e)[:200]}")
                continue
        p["src"], p["key"] = str(out), f"clips/{Path(p['clip']).stem}-c{covers.VERSION}.mp4"
        p["cover_ms"] = covers.COVER_MS


def video_asset(post, svc):
    """The video, with its cover frame where Buffer can set one (Instagram and TikTok; it sends no custom cover
    images, and YouTube picks its own Shorts frame)."""
    v = {"url": post["video_url"]}
    if post.get("cover_ms") and svc in COVER_FRAME:
        v["metadata"] = {"thumbnailOffset": post["cover_ms"]}
    return [{"video": v}]


def refresh_covers(posts, state, now, dry=False):
    """Queued posts switch to the current video (the clip with its cover) and cover frame."""
    by_id = {p["id"]: p for p in posts}
    n = 0
    for k, v in state.items():
        pid, kind = k.rsplit("|", 1)
        p = by_id.get(pid)
        if (not v.get("buffer_id") or not p or not p.get("video_url") or v.get("video") == p["video_url"]
                or dt.datetime.fromisoformat(v["due"]) < now + dt.timedelta(minutes=20)):
            continue
        if dry:
            print(f"would switch video {k}")
            continue
        try:
            r = gql(EDIT, {"i": {"id": v["buffer_id"], "assets": video_asset(p, "story" if kind == "instagram_story" else kind)}})["editPost"]
            if "post" not in r:
                raise RuntimeError(r.get("message", "editPost failed"))
            v["video"] = p["video_url"]
            n += 1
        except Exception as e:
            log(f"FAILED video switch {k}: {str(e)[:200]}")
        save_state(state)
    if n:
        log(f"switched {n} queued posts to the clip with its cover")


def load(p, default):
    return json.loads(p.read_text()) if p.exists() else default


def install():
    DATA.mkdir(exist_ok=True)
    posts = build_posts()
    old = {p["id"]: p for p in load(POSTS, [])}
    add_covers(posts)
    for p in posts:
        prev = old.get(p["id"], {})
        if not p["src"]:
            continue
        src = Path(p["src"])
        key = p.pop("key", f"clips/{p['clip']}")
        url_now = r2_conf()["public_url"].rstrip("/") + "/" + urllib.parse.quote(key)
        if prev.get("video_url") == url_now and prev.get("size") == src.stat().st_size:
            p["video_url"], p["size"] = prev["video_url"], prev["size"]
            continue
        print(f"uploading {p['clip']} ({src.stat().st_size / 1e6:.0f} MB)…", flush=True)
        url = r2_put(src, key)
        if not public_ok(url, src.stat().st_size):
            sys.exit(f"Uploaded, but the public link doesn't work: {url}\n"
                     "Check that public access (r2.dev or a custom domain) is on for the bucket.")
        p["video_url"], p["size"] = url, src.stat().st_size
    for p in posts:
        p.pop("src", None)
    POSTS.write_text(json.dumps(posts, indent=1, ensure_ascii=False))
    app = DATA / "app"
    app.mkdir(exist_ok=True)
    shutil.copy2(__file__, app / "buffer_poster.py")
    shutil.copy2(HERE / "youtube_library.py", app / "youtube_library.py")
    shutil.copy2(HERE / "facebook_kit.py", app / "facebook_kit.py")
    LAUNCHD.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
 <key>Label</key><string>com.stepbae.buffer</string>
 <key>ProgramArguments</key><array>
  <string>/usr/bin/python3</string><string>{app / 'buffer_poster.py'}</string><string>run</string>
 </array>
 <key>StartCalendarInterval</key><dict><key>Hour</key><integer>7</integer><key>Minute</key><integer>0</integer></dict>
 <key>StandardOutPath</key><string>{DATA / 'launchd.out'}</string>
 <key>StandardErrorPath</key><string>{DATA / 'launchd.out'}</string>
</dict></plist>
""")
    subprocess.run(["launchctl", "unload", str(LAUNCHD)], capture_output=True)
    subprocess.run(["launchctl", "load", str(LAUNCHD)], check=True)
    ready = sum(1 for p in posts if p.get("video_url"))
    log(f"installed: {len(posts)} posts, {ready} with clips on R2; daily run at 7 am")


# ---------- scheduling ----------

def save_state(state):
    """Writes scheduled.json, keeping the previous copy as scheduled.json.bak. It never drops entries:
    a state with fewer posts than the file on disk is a bug, so it stops instead of losing the record."""
    old = load(STATE, {})
    if len(state) < len(old):
        raise RuntimeError(f"refusing to save {len(state)} entries over {len(old)}")
    if STATE.exists():
        shutil.copy2(STATE, STATE.with_suffix(".json.bak"))
    STATE.write_text(json.dumps(state, indent=1))


def due_time(p, now):
    h, m = SLOT_TIMES[p["slot"]]
    due = dt.datetime.combine(dt.date.fromisoformat(p["date"]), dt.time(h, m)).astimezone()
    if due < now + dt.timedelta(minutes=10) and due.date() == now.date():
        due = now + dt.timedelta(minutes=15)   # today's post whose time has passed: post soon
    return due


def run(dry=False):
    now = dt.datetime.now().astimezone()
    posts = load(POSTS, [])
    state = load(STATE, {})
    chans = buffer_channels()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import youtube_library
    lib_url = youtube_library.library_url()
    refresh_queued(posts, state, chans, lib_url, now, dry)
    refresh_covers(posts, state, now, dry)
    horizon = now.date() + dt.timedelta(days=DAYS_AHEAD)
    done = 0
    for p in sorted(posts, key=lambda p: (p["date"], p["slot"])):
        d = dt.date.fromisoformat(p["date"])
        if d < now.date() or d > horizon or not p.get("video_url"):
            continue
        due = due_time(p, now)
        targets = [(c, c["service"]) for c in chans]
        if p["slot"] == 1:   # one Story a day (the noon clip) keeps Instagram under Buffer's 10-post queue
            targets += [(c, "instagram_story") for c in chans if c["service"] == "instagram" and IG_STORY_AFTER is not None]
        for c, kind in targets:
            if not wants(c["service"], p["platforms"]) or c["service"] == "linkedin":
                continue   # LinkedIn runs on its own one-a-day queue (schedule_linkedin)
            if kind == "youtube" and yt_manual(p):
                continue   # Step uploads this Short himself (see YT_MANUAL_START)
            story = kind == "instagram_story"
            when = due + dt.timedelta(minutes=IG_STORY_AFTER) if story else due
            if when < now + dt.timedelta(minutes=10):
                when = now + dt.timedelta(minutes=15)
            k = f"{p['id']}|{kind}"
            if k in state and state[k].get("buffer_id"):
                continue
            label = f"{p['date']} slot {p['slot']} {kind:9} {when:%a %b %d %I:%M %p}  {p['hook']}"
            if dry:
                print("would schedule:", label)
                continue
            try:
                bid = create_post(c, p, when, lib_url, story)
                state[k] = {"buffer_id": bid, "due": when.isoformat(), "at": now.isoformat(), "lib": lib_key(lib_url),
                            "video": p["video_url"]}
                log("scheduled " + label)
                done += 1
            except Exception as e:
                state[k] = {"error": str(e)[:300], "at": now.isoformat()}
                log(f"FAILED {label}: {e}")
            save_state(state)
    done += schedule_linkedin(posts, state, chans, lib_url, now, horizon, dry)
    if not dry:
        log(f"run done: {done} new posts scheduled")
        try:
            youtube_library.sync(sys.modules[__name__])
        except Exception as e:
            log(f"library sync failed: {str(e)[:300]}")
        try:
            import facebook_kit
            facebook_kit.publish(sys.modules[__name__], youtube_library.library_url())
        except Exception as e:
            log(f"Facebook page failed: {str(e)[:300]}")


LI_TIME = (12, 0)   # LinkedIn: one post a day at noon, never two on the same day


def linkedin_order(posts):
    """LinkedIn clips in posting order: calendar order, but a multi-part series stays together
    (all parts follow the date of part 1)."""
    import re
    li = [p for p in posts if p.get("video_url") and wants("linkedin", p["platforms"])]
    series = lambda p: re.sub(r"-part\d+$", "", Path(p["clip"]).stem)
    first = {}
    for p in li:
        first[series(p)] = min(first.get(series(p), p["date"]), p["date"])
    return sorted(li, key=lambda p: (first[series(p)], series(p), p["date"], p["slot"]))


def schedule_linkedin(posts, state, chans, lib_url, now, horizon, dry=False):
    """LinkedIn rolls on its own: the next unposted clip goes on the first day after the last LinkedIn
    post, one a day, so it never doubles up to 'catch up' with the other platforms."""
    chan = next((c for c in chans if c["service"] == "linkedin"), None)
    if not chan:
        return 0
    taken = [dt.datetime.fromisoformat(v["due"]).astimezone().date()
             for k, v in state.items() if k.endswith("|linkedin") and v.get("buffer_id")]
    day = max([now.date()] + [d + dt.timedelta(days=1) for d in taken])
    if day == now.date() and now.time() >= dt.time(LI_TIME[0] - 1, 50):
        day += dt.timedelta(days=1)
    done = 0
    for p in linkedin_order(posts):
        if day > horizon:
            break
        k = f"{p['id']}|linkedin"
        if k in state and state[k].get("buffer_id"):
            continue
        when = dt.datetime.combine(day, dt.time(*LI_TIME)).astimezone()
        label = f"{p['date']} slot {p['slot']} linkedin  {when:%a %b %d %I:%M %p}  {p['hook']}"
        if dry:
            print("would schedule:", label)
        else:
            try:
                bid = create_post(chan, p, when, lib_url)
                state[k] = {"buffer_id": bid, "due": when.isoformat(), "at": now.isoformat(), "lib": lib_key(lib_url),
                            "video": p["video_url"]}
                log("scheduled " + label)
                done += 1
            except Exception as e:
                state[k] = {"error": str(e)[:300], "at": now.isoformat()}
                log(f"FAILED {label}: {e}")
                break
            save_state(state)
        day += dt.timedelta(days=1)
    return done


def status():
    posts, state = load(POSTS, []), load(STATE, {})
    ok = sum(1 for v in state.values() if v.get("buffer_id"))
    bad = {k: v["error"] for k, v in state.items() if v.get("error") and not v.get("buffer_id")}
    film = [f"{p['date']} {p['hook']}" for p in posts if not p.get("video_url")]
    print(f"posts in plan: {len(posts)} · scheduled in Buffer: {ok} · failed: {len(bad)}")
    for k, v in bad.items():
        print("  failed:", k, "→", v[:150])
    print(f"waiting for a filmed video ({len(film)}):", *film[:8], "…" if len(film) > 8 else "", sep="\n  ")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "install":
        install()
    elif cmd == "run":
        run()
    elif cmd == "plan":
        if not POSTS.exists():   # dry run before install: build in memory, pretend clips are uploaded
            ps = build_posts()
            for p in ps:
                if p["src"]:
                    p["video_url"] = "(not uploaded yet)"
            DATA.mkdir(exist_ok=True)
            POSTS.write_text(json.dumps(ps, indent=1, ensure_ascii=False))
            try:
                run(dry=True)
            finally:
                POSTS.unlink()
        else:
            run(dry=True)
    elif cmd == "status":
        status()
    elif cmd == "channels":
        for c in buffer_channels():
            print(c["service"], c["name"], c["id"])
    else:
        sys.exit(__doc__)
