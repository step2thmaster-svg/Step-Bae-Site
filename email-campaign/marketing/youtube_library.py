"""The WMDA library on YouTube: series playlists, the Guild's full-stream links, and the feed for stepbae.com/watch.

Commands
    auth <client_secret.json>   one time: connects the @stepbae channel. Opens Google sign-in; choose the
                                channel and click Allow. Saves the login in Keychain and deletes the file.
    sync                        runs after every buffer_poster run (7 am). For each Short that went live:
                                  - finds its YouTube link through Buffer
                                  - adds it to its series playlist and to "WMDA 2016: The Full Library"
                                  - makes sure its description links the Guild's full stream at that moment
                                  - publishes the Watch page feed (library/wmda.js on R2)
                                Without the YouTube connection it still publishes the feed; playlists wait.
    status                      what's in the library, and what's connected.

Secrets in Keychain, never in files:
    stepbae-youtube-client   the OAuth client JSON from Google Cloud (account "google")
    stepbae-youtube-token    the refresh token (account "google")
State: ~/stepbae-buffer/library.json
"""
import csv
import datetime as dt
import hashlib
import http.server
import json
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

DATA = Path.home() / "stepbae-buffer"
LIB = DATA / "library.json"
HERE = Path(__file__).resolve().parent
CHANNEL_URL = "https://www.youtube.com/@stepbae"
SITE_WATCH = "https://www.stepbae.com/watch"
FEED_KEY = "library/wmda.js"
SCOPE = "https://www.googleapis.com/auth/youtube"
YT = "https://www.googleapis.com/youtube/v3"

# the Guild's full streams on their YouTube channel, by competition day
STREAMS = {1: "DK9-J9UKqiM", 2: "Un2GkbiOgFc"}

# playlists, in the order the Watch page shows them. "all" holds every clip.
PLAYLISTS = {
    "all": ("WMDA 2016: The Full Library",
            "Every clip from the 2nd World Mixed Dental Arts Championship (2016), called live by Step Bae and "
            "Eugene Royzengurt. New clips every day."),
    "porcelain": ("Porcelain Secrets · WMDA 2016",
                  "How master ceramists build porcelain, in four parts, live from the 2nd WMDA."),
    "competitors": ("Meet the Competitors · WMDA 2016",
                    "The technicians who came to compete at the 2nd WMDA: who they are and why they came."),
    "bench": ("At the Bench · WMDA 2016",
              "Live from the competition benches: shade, stain, glaze, the rules and the clock."),
    "removable": ("The Removable Side · WMDA 2016",
                  "Dentures, wax-ups and gum color: the removable competition at the 2nd WMDA."),
    "demos": ("Live Demos · WMDA 2016", "Guest demonstrations and lectures from the 2nd WMDA."),
    "hosts": ("Meet Your Hosts · WMDA 2016", "Step Bae and Eugene Royzengurt, the worst two announcers. On purpose."),
}
PLAYLIST_FOOTER = ("\n\nFootage: Dental Technicians Guild. Full streams: "
                   f"Day 1 https://www.youtube.com/watch?v={STREAMS[1]} · Day 2 https://www.youtube.com/watch?v={STREAMS[2]}\n"
                   "Watch the full library: stepbae.com/watch")


def series_key(series):
    s = series.lower()
    for words, key in ((("porcelain",), "porcelain"),
                       (("removable", "denture", "custom wax"), "removable"),
                       (("competitor", "master since"), "competitors"),
                       (("demo", "guest"), "demos"),
                       (("hosts",), "hosts")):
        if any(w in s for w in words):
            return key
    return "bench"   # At the bench, Live from the bench, Dentists at Our Bench, The rules, Final countdown, —


def seconds(t):
    first = re.split(r"[–-]", t)[0].strip()
    parts = [int(x) for x in re.findall(r"\d+", first)]
    total = 0
    for x in parts:
        total = total * 60 + x
    return total


def clip_meta():
    """{clip file: {series, playlist, day, t, guild_url}} from the clip review sheets."""
    sheets = [("wmda-2016-clips.csv", 1), ("wmda-2016-day2-clips-review.csv", 2),
              ("wmda-2016-day2-clips.csv", 2), ("wmda-2016-day2-more-clips.csv", 2)]
    out = {}
    for name, day in sheets:
        p = HERE / name
        if not p.exists():
            continue
        for r in csv.DictReader(open(p, newline="", encoding="utf-8-sig")):
            f = (r.get("file") or "").strip()
            if not f or f in out:
                continue
            series = next((v for k, v in r.items() if k and "series" in k.lower() and v and v.strip()), "")
            t = next((v for k, v in r.items() if k and "source time" in k.lower() and v and v.strip()), "")
            if not t:
                continue
            sec = seconds(t)
            out[f] = {"series": series.strip(), "playlist": series_key(series), "day": day, "t": sec,
                      "guild_url": f"https://www.youtube.com/watch?v={STREAMS[day]}&t={sec}s"}
    return out


# ---------- small helpers ----------

def load(p, default):
    return json.loads(p.read_text()) if p.exists() else default


def kc(service):
    out = subprocess.run(["security", "find-generic-password", "-s", service, "-w"], capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else None


def kc_save(service, value):
    subprocess.run(["security", "add-generic-password", "-U", "-s", service, "-a", "google", "-w", value],
                   check=True, capture_output=True)


def http_json(url, data=None, method=None, headers=None):
    body = None
    h = dict(headers or {})
    if isinstance(data, dict) and h.get("Content-Type") == "application/json":
        body = json.dumps(data).encode()
    elif data is not None:
        body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, body, h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} {url.split('?')[0]}: {e.read()[:400]!r}")


def site_live():
    """True once stepbae.com/watch is pushed and serving the Watch page."""
    try:
        req = urllib.request.Request(SITE_WATCH, headers={"User-Agent": "curl/8.7.1"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200 and b"WMDA Library" in r.read(200000)
    except Exception:
        return False


def library_url():
    """Where "Watch the full WMDA library" points: the Watch page once it's live, until then the
    Full Library playlist, and before that exists, the channel."""
    if site_live():
        return SITE_WATCH
    pid = load(LIB, {}).get("playlists", {}).get("all")
    return f"https://www.youtube.com/playlist?list={pid}" if pid else CHANNEL_URL


# ---------- YouTube ----------

def client():
    raw = kc("stepbae-youtube-client")
    if not raw:
        return None
    c = json.loads(raw)
    return c.get("installed") or c.get("web")


_token = {}


def access_token():
    if _token.get("exp", 0) > dt.datetime.now().timestamp() + 60:
        return _token["v"]
    c, rt = client(), kc("stepbae-youtube-token")
    if not (c and rt):
        return None
    r = http_json("https://oauth2.googleapis.com/token", {
        "client_id": c["client_id"], "client_secret": c["client_secret"],
        "refresh_token": rt, "grant_type": "refresh_token"})
    _token.update(v=r["access_token"], exp=dt.datetime.now().timestamp() + r.get("expires_in", 3600))
    return _token["v"]


def yt(method, path, params, body=None):
    url = f"{YT}/{path}?" + urllib.parse.urlencode(params)
    h = {"Authorization": "Bearer " + access_token()}
    if body is not None:
        h["Content-Type"] = "application/json"
    # YouTube often answers 409 ABORTED / 503 right after a playlist is created: wait and try again
    for wait in (3, 8, 20, 0):
        try:
            return http_json(url, body, method, h)
        except RuntimeError as e:
            if not wait or not any(c in str(e) for c in ("HTTP 409", "HTTP 503", "HTTP 500")):
                raise
            time.sleep(wait)


def auth(client_file):
    src = Path(client_file).expanduser()
    c = json.loads(src.read_text())
    inst = c.get("installed") or c.get("web")
    if not inst:
        sys.exit("That file isn't an OAuth client. In Google Cloud, create an OAuth client ID of type Desktop app.")
    got = {}
    state = secrets.token_urlsafe(16)

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("state", [""])[0] == state:
                got.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            msg = "Connected. You can close this tab." if "code" in got else "Something went wrong: " + got.get("error", "no code")
            self.wfile.write(f"<h2 style='font-family:sans-serif'>STEPBAE YouTube library: {msg}</h2>".encode())

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    redirect = f"http://127.0.0.1:{srv.server_port}"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": inst["client_id"], "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent", "state": state})
    print("Opening Google sign-in. Pick the @stepbae channel (Step Bae), then Allow.\nIf no browser opens, go to:\n" + url)
    subprocess.run(["open", url])
    t = threading.Thread(target=lambda: [srv.handle_request() for _ in range(5) if "code" not in got and "error" not in got])
    t.start()
    t.join(600)
    srv.server_close()
    if "code" not in got:
        sys.exit("No sign-in came back: " + got.get("error", "timed out"))
    r = http_json("https://oauth2.googleapis.com/token", {
        "client_id": inst["client_id"], "client_secret": inst["client_secret"], "code": got["code"],
        "redirect_uri": redirect, "grant_type": "authorization_code"})
    if "refresh_token" not in r:
        sys.exit("Google didn't return a refresh token. Remove the app at myaccount.google.com/permissions and run auth again.")
    kc_save("stepbae-youtube-client", json.dumps(c))
    kc_save("stepbae-youtube-token", r["refresh_token"])
    me = yt("GET", "channels", {"part": "snippet", "mine": "true"}).get("items", [])
    name = me[0]["snippet"]["title"] if me else "(no channel)"
    print(f"Connected to the YouTube channel: {name}")
    if me and "bae" not in name.lower():
        print("That doesn't look like @stepbae. Run auth again and pick that channel.")
    try:
        src.unlink()
        print(f"Saved in Keychain and deleted {src.name}.")
    except OSError:
        print(f"Saved in Keychain. You can delete {src} now.")


def ensure_playlist(lib, key):
    if key in lib["playlists"]:
        return lib["playlists"][key]
    title, desc = PLAYLISTS[key]
    r = yt("POST", "playlists", {"part": "snippet,status"},
           {"snippet": {"title": title, "description": desc + PLAYLIST_FOOTER},
            "status": {"privacyStatus": "public"}})
    lib["playlists"][key] = r["id"]
    return r["id"]


def fix_description(video_id, description):
    """Gives a live Short the current description (with the Guild link) unless it already has it."""
    items = yt("GET", "videos", {"part": "snippet", "id": video_id}).get("items", [])
    if not items:
        return False
    sn = items[0]["snippet"]
    if "Full stream:" in sn.get("description", ""):
        return True
    keep = {k: sn[k] for k in ("title", "categoryId", "tags", "defaultLanguage") if k in sn}
    keep["description"] = description.replace("<", "").replace(">", "")[:5000]
    yt("PUT", "videos", {"part": "snippet"}, {"id": video_id, "snippet": keep})
    return True


# ---------- sync ----------

POST_Q = "query($i: PostId!){ post(input:{id:$i}){ id status externalLink } }"


def video_id(link):
    m = re.search(r"(?:shorts/|[?&]v=|youtu\.be/)([\w-]{11})", link or "")
    return m.group(1) if m else None


def sync(bp=None):
    if bp is None:
        import buffer_poster as bp
    lib = load(LIB, {"videos": {}, "playlists": {}})
    posts = {p["id"]: p for p in load(bp.POSTS, [])}
    state = load(bp.STATE, {})
    now = dt.datetime.now().astimezone()
    found = 0
    for k, v in state.items():
        pid, svc = k.rsplit("|", 1)
        if svc != "youtube" or not v.get("buffer_id") or pid in lib["videos"] or pid not in posts:
            continue
        if dt.datetime.fromisoformat(v["due"]) > now:
            continue
        try:
            post = bp.gql(POST_Q, {"i": v["buffer_id"]})["post"]
        except Exception as e:
            bp.log(f"library: couldn't look up {pid}: {e}")
            continue
        vid = video_id(post.get("externalLink"))
        if not vid:
            if post.get("status") in ("error", "failed"):
                bp.log(f"library: YouTube post failed in Buffer: {pid}")
            continue
        p = posts[pid]
        lib["videos"][pid] = {"v": vid, "title": p["yt_title"], "playlist": p.get("playlist", "bench"),
                              "date": p["date"], "slot": p["slot"], "guild": p.get("guild_url", ""),
                              "added": [], "desc_ok": False}
        found += 1
        bp.log(f"library: live on YouTube: {p['yt_title']} → https://www.youtube.com/shorts/{vid}")

    connected = False
    try:
        connected = bool(access_token())
    except Exception as e:
        bp.log(f"library: YouTube login failed, playlists wait: {e}")
    if connected:
        lib_url = library_url()
        for pid, item in sorted(lib["videos"].items(), key=lambda kv: (kv[1]["date"], kv[1]["slot"])):
            try:
                if not item["desc_ok"] and pid in posts:
                    item["desc_ok"] = fix_description(item["v"], bp.caption_for(posts[pid], "youtube", lib_url))
                    if item["desc_ok"]:
                        bp.log(f"library: description has the Guild link: {item['title']}")
                for key in ("all", item["playlist"]):
                    if key in item["added"]:
                        continue
                    yt("POST", "playlistItems", {"part": "snippet"},
                       {"snippet": {"playlistId": ensure_playlist(lib, key),
                                    "resourceId": {"kind": "youtube#video", "videoId": item["v"]}}})
                    item["added"].append(key)
                    bp.log(f"library: added to {PLAYLISTS[key][0]}: {item['title']}")
            except Exception as e:
                bp.log(f"library: YouTube update failed for {item['title']}: {str(e)[:300]}")
            LIB.write_text(json.dumps(lib, indent=1, ensure_ascii=False))
    LIB.write_text(json.dumps(lib, indent=1, ensure_ascii=False))
    publish_feed(bp, lib, posts)
    if found:
        bp.log(f"library: {found} new Shorts; {len(lib['videos'])} in the library")


def publish_feed(bp, lib, posts):
    """library/wmda.js on R2: the Watch page loads it with a script tag (no CORS needed)."""
    vids = sorted(lib["videos"].values(), key=lambda x: (x["date"], x["slot"]))
    feed = {
        "updated": dt.datetime.now().astimezone().isoformat(timespec="minutes"),
        "channel": CHANNEL_URL,
        "streams": {d: f"https://www.youtube.com/watch?v={v}" for d, v in STREAMS.items()},
        "series": [{"key": k, "title": t.split(" · ")[0].replace("WMDA 2016: ", ""),
                    "playlist": lib["playlists"].get(k)} for k, (t, _) in PLAYLISTS.items()],
        "videos": [{"v": x["v"], "title": x["title"], "series": x["playlist"], "date": x["date"],
                    "guild": x["guild"]} for x in vids],
        "coming": sum(1 for p in posts.values() if p.get("video_url") and p.get("playlist")) - len(vids),
    }
    body = ("window.WMDA_LIBRARY = " + json.dumps(feed, ensure_ascii=False) + ";\n").encode()
    digest = hashlib.sha256(body.split(b'"channel"')[1]).hexdigest()   # ignore the timestamp
    if lib.get("feed_hash") == digest:
        return
    bp.r2_put_bytes(body, FEED_KEY, "application/javascript; charset=utf-8", "public, max-age=300")
    lib["feed_hash"] = digest
    LIB.write_text(json.dumps(lib, indent=1, ensure_ascii=False))
    bp.log(f"library: Watch page feed updated ({len(vids)} clips)")


def status():
    lib = load(LIB, {"videos": {}, "playlists": {}})
    print("YouTube connected:", "yes" if kc("stepbae-youtube-token") else "no (run: auth <client_secret.json>)")
    print("library link in captions:", library_url())
    print(f"clips live: {len(lib['videos'])}")
    for k, pid in lib["playlists"].items():
        n = sum(1 for v in lib["videos"].values() if k in v["added"])
        print(f"  {PLAYLISTS[k][0]}: {n} clips  https://www.youtube.com/playlist?list={pid}")
    waiting = [v["title"] for v in lib["videos"].values() if len(v["added"]) < 2]
    if waiting:
        print(f"  not in playlists yet: {len(waiting)}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    sys.path.insert(0, str(HERE))
    if cmd == "auth" and len(sys.argv) > 2:
        auth(sys.argv[2])
    elif cmd == "sync":
        sync()
    elif cmd == "status":
        status()
    else:
        sys.exit(__doc__)
