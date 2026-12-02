"""Meta posting kit: one page for Instagram (Reels + the daily Story) and the Facebook profile, posted by Step
through Meta Business Suite / the apps. Instagram left Buffer on Nov 26 2026 (its slot went to LinkedIn), so every
Instagram post from IG_START on is listed here; Facebook was already by hand.

Meta lets no app post to a personal profile (Buffer only reaches Pages), so Step posts these by hand.
Instagram's auto-share to Facebook skips posts published through Buffer (Meta only cross-posts what's made in the
Instagram app), so this page lists every clip meant for Facebook. It makes that one minute a day: each post has the
clip, "Copy caption", "Download video" (computer) and "Share video" (phone share sheet, pick Facebook).
"Mark posted" is remembered on the phone.

The page lives on R2 next to the clips (same origin, so the phone can fetch the video file to share it) at an
unguessable address stored in ~/stepbae-buffer/fbkit.json. buffer_poster.py rebuilds it every morning.
    python3 facebook_kit.py        rebuild now and print the address
"""
import datetime as dt
import html
import json
import secrets
import sys
from pathlib import Path

DATA = Path.home() / "stepbae-buffer"
CONF = DATA / "fbkit.json"
START = "2026-11-24"          # first day of the calendar: everything since then shows until marked posted
AHEAD = 8                      # days of upcoming posts included, so a week can be scheduled in one sitting
IG_START = ("2026-11-26", 2)   # first Instagram post not sent by Buffer (Instagram disconnected from Buffer on Nov 26)
TIMES = {1: "12:00 PM", 2: "3:00 PM"}   # Step, Nov 27: Instagram followers are least active at 6 PM
# YouTube Shorts Step uploads himself (buffer_poster.yt_manual): the 6 pm slot. Uploading in YouTube itself doesn't
# count toward Buffer's 2-a-day YouTube limit (Step, Dec 1).
YT_TIME = "6:00 PM"
YT_LISTS = {"all": "WMDA 2016: The Full Library", "porcelain": "Porcelain Secrets · WMDA 2016",
            "competitors": "Meet the Competitors · WMDA 2016", "bench": "At the Bench · WMDA 2016",
            "removable": "The Removable Side · WMDA 2016", "demos": "Live Demos · WMDA 2016",
            "hosts": "Meet Your Hosts · WMDA 2016"}


def address(bp):
    conf = json.loads(CONF.read_text()) if CONF.exists() else {}
    if "key" not in conf:
        conf["key"] = f"fb/{secrets.token_urlsafe(12)}.html"
        CONF.write_text(json.dumps(conf))
    return conf["key"], bp.r2_conf()["public_url"].rstrip("/") + "/" + conf["key"]


def publish(bp, lib_url):
    key, url = address(bp)
    last = (dt.date.today() + dt.timedelta(days=AHEAD)).isoformat()
    posts = []
    for p in sorted(bp.load(bp.POSTS, []), key=lambda p: (p["date"], p["slot"])):
        if not p.get("video_url") or not (START <= p["date"] <= last):
            continue
        ig = "Instagram" in p["platforms"] and (p["date"], p["slot"]) >= IG_START
        fb = "Facebook" in p["platforms"]
        yt = bp.wants("youtube", p["platforms"]) and bp.yt_manual(p)
        if not (ig or fb or yt):
            continue
        clean = lambda t: t.replace("<", "").replace(">", "")
        posts.append({"id": p["id"], "date": p["date"], "slot": p["slot"], "hook": p["hook"], "video": p["video_url"],
                      "time": TIMES.get(p["slot"], "") if (ig or fb) else YT_TIME, "ig": ig, "story": ig, "fb": fb,
                      # one caption: Step posts on Instagram and shares the same post to Facebook
                      "cap": bp.caption_for(p, "instagram" if ig else "facebook", lib_url) if (ig or fb) else "",
                      "yt": yt, "yt_time": YT_TIME,
                      "yt_title": clean(p["yt_title"])[:100] if yt else "",
                      "yt_desc": clean(bp.caption_for(p, "youtube", lib_url))[:5000] if yt else "",
                      "yt_lists": [YT_LISTS["all"], YT_LISTS.get(p.get("playlist", "bench"), YT_LISTS["bench"])] if yt else []})
    page = PAGE.replace("__POSTS__", json.dumps(posts, ensure_ascii=False).replace("</", "<\\/"))
    bp.r2_put_bytes(page.encode(), key, "text/html; charset=utf-8", "no-cache")
    return url


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Posts to do by hand</title>
<style>
:root { --bg:#f4ede3; --card:#fffaf3; --ink:#141210; --muted:#6b635a; --gold:#b98a4c; --line:#e3d8c8; --ok:#3f7d4e; }
@media (prefers-color-scheme: dark) { :root { --bg:#141210; --card:#1f1b17; --ink:#f4ede3; --muted:#a89f94; --gold:#d4a868; --line:#3a332b; --ok:#7cc48c; } }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font:16px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
main { max-width:640px; margin:0 auto; padding:20px 16px 60px; }
h1 { font-size:22px; margin:4px 0 2px; }
.sub { color:var(--muted); font-size:14px; margin:0 0 18px; }
h2 { font-size:13px; letter-spacing:.12em; text-transform:uppercase; color:var(--gold); margin:26px 0 10px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px; margin-bottom:14px; }
.card.done { opacity:.55; }
.meta { font-size:13px; color:var(--muted); }
.hook { font-weight:600; font-size:17px; margin:2px 0 10px; }
video { width:100%; max-height:420px; background:#000; border-radius:8px; display:block; }
.row { display:flex; gap:8px; margin-top:10px; }
button, .btn { flex:1; appearance:none; border:1px solid var(--gold); background:transparent; color:var(--ink);
  font:600 15px/1.2 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; padding:13px 10px;
  display:flex; align-items:center; justify-content:center; cursor:pointer; border-radius:10px; text-align:center; text-decoration:none; }
button.primary { background:var(--gold); color:#141210; }
details { margin-top:10px; font-size:14px; color:var(--muted); }
pre { white-space:pre-wrap; font:13px/1.45 inherit; font-family:inherit; margin:8px 0 0; color:var(--ink); }
label.posted { display:flex; align-items:center; gap:10px; margin-top:12px; font-size:15px; cursor:pointer; }
label.posted input { width:22px; height:22px; accent-color:var(--ok); }
.empty { color:var(--muted); font-size:15px; }
.toast { position:fixed; left:50%; bottom:24px; transform:translateX(-50%); background:var(--ink); color:var(--bg);
  padding:10px 16px; border-radius:20px; font-size:14px; opacity:0; transition:opacity .2s; pointer-events:none; }
.toast.on { opacity:1; }
.how { font-size:14px; color:var(--muted); background:var(--card); border:1px dashed var(--line); border-radius:12px; padding:12px 14px; }
.how ol { margin:6px 0 0; padding-left:20px; }
</style></head>
<body><main>
<h1>Instagram, Facebook + YouTube posts</h1>
<p class="sub">Everything to post by hand, by day. Buffer does TikTok, LinkedIn and the noon YouTube Short on its own.</p>
<div class="how"><strong style="color:var(--gold)">Always choose REEL, never POST</strong> (POST crops the vertical video to a square).<br>
<strong>Each clip, in the Instagram app:</strong><ol>
<li><b>Copy caption</b> here, then <b>Share video</b> (or <b>Download video</b> and save it to Photos).</li>
<li>In Instagram tap <b>+</b>, pick <b>REEL</b> at the bottom, choose the video, tap <b>Next</b>.</li>
<li>Paste the caption. Keep <b>Share to Facebook</b> on: that posts it to your Facebook profile too.</li>
<li>To post later: <b>More options</b> → <b>Schedule</b>, pick the card's date and time, then <b>Schedule</b>. Tick <b>Instagram Reel</b> and <b>Facebook</b> here.</li>
<li>Once the Reel is live, share it to your <b>Story</b>: open the Reel, tap the <b>paper plane</b> → <b>Add to story</b> → <b>Your story</b>. Then open the Story, tap <b>Highlight</b> → <b>WMDA</b>. Tick <b>Story</b>.</li></ol>
Meta Business Suite only works for Facebook Pages, so it isn't used.<br><br>
<strong style="color:var(--gold)">YouTube Short (cards marked YouTube)</strong><ol>
<li><b>Download video</b> (computer) or <b>Share video</b> → Save Video (phone).</li>
<li>Computer: <b>studio.youtube.com</b> → <b>Create</b> → <b>Upload videos</b>. Phone: YouTube app → <b>+</b> → <b>Upload a video</b>. It's vertical and short, so YouTube makes it a Short.</li>
<li><b>Copy title</b> and <b>Copy description</b> here and paste them.</li>
<li>Add it to both playlists shown on the card. Audience: <b>No, it's not made for kids</b>.</li>
<li>Visibility: <b>Schedule</b> for the card's date and time (Public), or <b>Public</b> now for a late one. Tick <b>YouTube Short</b>.</li></ol></div>
<div id="list"></div>
</main><div class="toast" id="toast"></div>
<script>
const POSTS = __POSTS__;
const KEYS = { fb: 'fb-posted', ig: 'ig-posted', story: 'story-posted', yt: 'yt-posted' };
const store = {
  get(t) { try { return JSON.parse(localStorage.getItem(KEYS[t]) || '{}') } catch { return {} } },
  set(t, v) { try { localStorage.setItem(KEYS[t], JSON.stringify(v)) } catch {} },
};
const tasks = (p) => ['ig', 'story', 'fb', 'yt'].filter((t) => p[t]);
const isDone = (p, m) => tasks(p).every((t) => m[t][p.id]);
const marks = () => ({ fb: store.get('fb'), ig: store.get('ig'), story: store.get('story'), yt: store.get('yt') });
const today = new Date(); const pad = (n) => String(n).padStart(2, '0');
const todayStr = `${today.getFullYear()}-${pad(today.getMonth() + 1)}-${pad(today.getDate())}`;
const nice = (d) => new Date(d + 'T12:00:00').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
const toast = (t) => { const el = document.getElementById('toast'); el.textContent = t; el.classList.add('on'); setTimeout(() => el.classList.remove('on'), 1800) };

async function copy(text, what) {
  try { await navigator.clipboard.writeText(text); toast(what + ' copied') }
  catch { const t = document.createElement('textarea'); t.value = text; document.body.appendChild(t); t.select(); document.execCommand('copy'); t.remove(); toast(what + ' copied') }
}
async function share(p, btn) {
  const label = btn.textContent; btn.textContent = 'Getting the video…'; btn.disabled = true;
  try {
    const blob = await (await fetch(p.video)).blob();
    const file = new File([blob], p.video.split('/').pop(), { type: 'video/mp4' });
    if (navigator.canShare && navigator.canShare({ files: [file] })) await navigator.share({ files: [file] });
    else window.location.href = p.video;
  } catch (e) { if (e.name !== 'AbortError') window.location.href = p.video }
  btn.textContent = label; btn.disabled = false;
}
function card(p, m) {
  const el = document.createElement('div'); el.className = 'card' + (isDone(p, m) ? ' done' : '');
  const esc = (s) => s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  const where = [p.ig && 'Instagram Reel', p.story && 'Story', p.fb && 'Facebook', p.yt && 'YouTube Short'].filter(Boolean).join(' · ');
  const label = { ig: 'Instagram Reel', story: 'Story (Reel shared, added to WMDA)', fb: 'Facebook', yt: 'YouTube Short' };
  el.innerHTML = `<div class="meta">${nice(p.date)} · ${p.time} · ${where}</div>
    <div class="hook">${esc(p.hook)}</div>
    <video controls playsinline preload="none" src="${p.video}#t=0.5"></video>
    <div class="row">${p.cap ? '<button class="c">Copy caption</button>' : ''}<a class="btn" href="${p.video}" download>Download video</a><button class="primary s">Share video</button></div>
    ${p.cap ? `<details><summary>Show caption</summary><pre>${esc(p.cap)}</pre></details>` : ''}
    ${p.yt ? `<div class="meta" style="margin-top:12px">YouTube Short · ${p.yt_time} · playlists: ${p.yt_lists.map(esc).join(' + ')}</div>
    <div class="row"><button class="yt1">Copy title</button><button class="yt2">Copy description</button></div>
    <details><summary>Show YouTube title and description</summary><pre>${esc(p.yt_title)}\n\n${esc(p.yt_desc)}</pre></details>` : ''}
    ${tasks(p).map((t) => `<label class="posted"><input type="checkbox" data-t="${t}" ${m[t][p.id] ? 'checked' : ''}> ${label[t]}: posted or scheduled</label>`).join('')}`;
  if (p.cap) el.querySelector('.c').onclick = () => copy(p.cap, 'Caption');
  if (p.yt) { el.querySelector('.yt1').onclick = () => copy(p.yt_title, 'Title'); el.querySelector('.yt2').onclick = () => copy(p.yt_desc, 'Description'); }
  el.querySelector('.s').onclick = (e) => share(p, e.target);
  el.querySelectorAll('input').forEach((i) => i.onchange = (e) => {
    const t = e.target.dataset.t; const s = store.get(t);
    if (e.target.checked) s[p.id] = 1; else delete s[p.id]; store.set(t, s); render() });
  return el;
}
function section(title, items, m, emptyText) {
  const list = document.getElementById('list'); const h = document.createElement('h2'); h.textContent = title; list.appendChild(h);
  if (!items.length) { const e = document.createElement('p'); e.className = 'empty'; e.textContent = emptyText; list.appendChild(e); return }
  items.forEach((p) => list.appendChild(card(p, m)));
}
function render() {
  const m = marks(); document.getElementById('list').innerHTML = '';
  const late = POSTS.filter((p) => p.date < todayStr && !isDone(p, m));
  const now = POSTS.filter((p) => p.date === todayStr);
  const next = POSTS.filter((p) => p.date > todayStr);
  const done = POSTS.filter((p) => p.date < todayStr && isDone(p, m)).reverse();
  if (late.length) section(`Catch up (${late.length})`, late, m, '');
  section('Today', now, m, 'Nothing to post by hand today.');
  section('Coming up', next, m, 'Nothing scheduled yet.');
  // finished clips stay here (untick one to move it back to Catch up)
  if (done.length) section(`Done (${done.length}) · untick to bring one back`, done, m, '');
}
render();
</script></body></html>
"""

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import buffer_poster as bp
    import youtube_library
    print(publish(bp, youtube_library.library_url()))
