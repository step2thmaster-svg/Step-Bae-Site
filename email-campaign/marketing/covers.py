"""Reel covers: a designed cover image for each clip, so the profile grids aren't black squares.

Every clip fades in from black, so Instagram and TikTok pick a black first frame as the cover. And the profile grid
shows only the middle 3:4 of a 9:16 video, which cuts off the hook title at the top of the clip.

This makes a 1080x1920 cover per clip: the clip's sharpest single-shot frame, the hook in big type and the series
name, all inside the middle 3:4 so the grid shows the whole thing. Buffer can't send a separate cover image (the
networks don't take one through it), so make_video puts the cover in as the clip's first 0.2 s, dissolving into the
clip, and buffer_poster.py points the cover (thumbnailOffset) at it.

    python3 covers.py 10-i-want-a-jacket.mp4 ...   render these clips' covers into ~/stepbae-buffer/covers/
"""
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DATA = Path.home() / "stepbae-buffer"
OUT = DATA / "covers"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
VERSION = 2          # bump when the design changes, so every cover is re-rendered and re-uploaded
HOLD = 0.2           # seconds the cover shows before the clip dissolves in
COVER_MS = 100       # where the cover frame sits in the finished video


def picture_box(im):
    """Where the picture sits in the 1080x1920 clip. Day 1 clips fill y 192 to 1630 (speaker label at the top,
    captions near the bottom); Day 2 clips have a shorter picture in the middle with the captions below it."""
    w, h = im.size
    px = im.load()
    def busy(y):
        bg = px[2, y]
        return sum(1 for x in range(0, w, 8) if abs(px[x, y] - bg) > 14) / (w / 8) > 0.3
    if sum(busy(y) for y in range(330, 470, 4)) > 20:      # picture already at y 330-470: the Day 1 layout
        return 320, 1430
    return 504, 1314                  # Day 2: the picture block is always this band


def sharpness(im):
    from PIL import ImageFilter, ImageStat
    return ImageStat.Stat(im.convert("L").filter(ImageFilter.FIND_EDGES)).mean[0]


def stacked(pic):
    """True when the picture is two camera shots stacked (a hard horizontal seam across the middle)."""
    from PIL import Image
    g = pic.convert("L").resize((120, max(2, pic.size[1] // 4)), Image.BILINEAR)
    w, h = g.size
    px = g.load()
    diffs = [sum(abs(px[x, y] - px[x, y + 1]) for x in range(w)) / w for y in range(h - 1)]
    mid = diffs[h // 5: h * 4 // 5]
    if not mid:
        return False
    med = sorted(diffs)[len(diffs) // 2] or 1
    return max(mid) > 25 and max(mid) > 6 * med


def pick_frame(src, out_png):
    """The sharpest of 11 frames from 2 s to 12 s (after the fade-in, and not mid-transition), cropped to the
    picture only: no title band, speaker label or captions. Returns the frame's time in ms."""
    from PIL import Image
    best = None
    for n, t in enumerate(range(2000, 12001, 1000)):
        f = out_png.with_name(f"cand{n}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t / 1000}", "-i", str(src), "-frames:v", "1", str(f)],
                       capture_output=True)
        if not f.exists():
            continue
        im = Image.open(f).convert("RGB")
        top, bottom = picture_box(im.convert("L"))
        pic = im.crop((0, top, im.size[0], bottom))
        score = sharpness(pic) * (0.4 if stacked(pic) else 1)
        if best is None or score > best[0]:
            best = (score, t, pic)
    if best is None:
        raise RuntimeError(f"frame grab failed for {src}")
    best[2].save(out_png)
    return best[1]


def series_label(s):
    s = (s or "").strip()
    return "" if s in ("", "—", "series") else s.upper()


TEMPLATE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600&family=Montserrat:wght@500;600;700&display=swap" rel="stylesheet">
<style>
html,body{margin:0;width:1080px;height:1920px;background:#121010;overflow:hidden}
.c{position:relative;width:1080px;height:1920px;background:#121010;color:#f4ede3}
/* the grid shows y 240 to 1680; everything that matters sits inside it */
.ph{position:absolute;left:0;top:240px;width:1080px;height:930px;background:url("__IMG__") center/cover no-repeat;
  -webkit-mask-image:linear-gradient(180deg,#000 0,#000 62%,transparent 100%);filter:saturate(.92) contrast(1.05)}
.ph:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(18,16,16,.85) 0,rgba(18,16,16,.45) 9%,transparent 20%)}
.eyebrow{position:absolute;left:0;right:0;top:282px;text-align:center;font:600 24px/1 Montserrat,sans-serif;
  letter-spacing:.32em;color:#d4a868;text-shadow:0 2px 12px rgba(0,0,0,.8)}
.txt{position:absolute;left:80px;right:80px;top:1060px;height:520px;display:flex;flex-direction:column;
  justify-content:center;align-items:center;text-align:center}
.series{font:600 26px/1.2 Montserrat,sans-serif;letter-spacing:.24em;color:#d4a868}
.rule{width:90px;height:2px;background:#b98a4c;margin:30px 0}
h1{margin:0;font:600 __SIZE__px/1.02 "Cormorant Garamond",serif;text-wrap:balance}
.foot{position:absolute;left:0;right:0;top:1608px;text-align:center;font:600 24px/1 Montserrat,sans-serif;
  letter-spacing:.3em;color:rgba(244,237,227,.55)}
.foot b{color:#f4ede3;font-weight:600;letter-spacing:.3em}
</style></head><body><div class="c">
<div class="ph"></div>
<div class="eyebrow">2ND WMDA · 2016</div>
<div class="txt">__SERIES__<h1>__HOOK__</h1></div>
<div class="foot"><b>STEPBAE</b> · TOOTHMASTER</div>
</div></body></html>"""


def render(clip_file, hook, series, src):
    """Writes ~/stepbae-buffer/covers/<clip>.jpg and returns (path, offset_ms)."""
    OUT.mkdir(parents=True, exist_ok=True)
    stem = Path(clip_file).stem
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        frame = tmp / "frame.png"
        offset = pick_frame(src, frame)
        n = len(hook)
        size = 118 if n <= 22 else 104 if n <= 34 else 92 if n <= 48 else 80
        s = series_label(series)
        page = (TEMPLATE.replace("__IMG__", frame.as_uri()).replace("__SIZE__", str(size))
                .replace("__HOOK__", html.escape(hook))
                .replace("__SERIES__", f'<div class="series">{html.escape(s)}</div><div class="rule"></div>' if s else ""))
        (tmp / "c.html").write_text(page)
        png = tmp / "c.png"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1080,1920",
                        "--virtual-time-budget=6000", "--allow-file-access-from-files",
                        f"--screenshot={png}", (tmp / "c.html").as_uri()], capture_output=True, timeout=90)
        if not png.exists():
            raise RuntimeError(f"cover render failed for {clip_file}")
        out = OUT / f"{stem}.jpg"
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "90", str(png), "--out", str(out)],
                       capture_output=True, check=True)
    return out, offset


def make_video(src, cover, out):
    """The clip with its cover as the first HOLD seconds, dissolving into the clip (the sound starts with it)."""
    ms = int(HOLD * 1000)
    fc = (f"[0]format=yuv420p,setsar=1,fps=30,settb=1/30[a];[1:v]setsar=1,fps=30,settb=1/30[b];"
          f"[a][b]xfade=transition=fade:duration={HOLD}:offset={HOLD}[v];[1:a]adelay={ms}|{ms}[au]")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", str(HOLD * 2 + 0.1),
                        "-i", str(cover), "-i", str(src), "-filter_complex", fc, "-map", "[v]", "-map", "[au]",
                        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"video with cover failed: {r.stderr[-300:]}")
    return out


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_posting_kit import find_clip
    from youtube_library import clip_meta
    meta = clip_meta()
    posts = {p["clip"]: p for p in json.loads((DATA / "posts.json").read_text()) if p.get("clip")}
    for c in sys.argv[1:]:
        p = posts[c]
        path, off = render(c, p["hook"], meta.get(c, {}).get("series"), find_clip(c))
        print(path, off)
