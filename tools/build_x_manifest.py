#!/usr/bin/env python3
"""Build the weekly X post manifest from the per-day X log files.

    python3 tools/build_x_manifest.py 2026-12-12            # week starting Saturday 2026-12-12
    python3 tools/build_x_manifest.py 2026-12-12 --check-urls
    python3 tools/build_x_manifest.py 2026-12-12 --status draft

Reads  <x-log>/YYYY-MM-DD.md for the Saturday and the next 6 days.
Writes ocweb/x/weeks/<saturday>.json and, if that week is the newest one in
x/weeks/, also ocweb/x/latest.json (a full copy of the week).

Options:
  --x-log DIR        where the x-log files live (default /workspace/x-log)
  --times FILE       JSON of X posting times, {"YYYY-MM-DD": {"still": "10:00", "v1": "12:30", ...}}
                     (default tools/x_times/<saturday>.json if it exists)
  --status S         approved (default) | draft
  --check-urls       GET every media URL on playorangecat.com and compare sha256
  --no-latest        don't touch x/latest.json
  --dry-run          print the manifest, write nothing

Exit code 1 if any post or media fails a check (the manifest is still written,
with the problems listed in its "checks" block, so nothing is silently changed).
"""
import argparse, datetime as dt, hashlib, json, os, re, subprocess, sys, urllib.request
from zoneinfo import ZoneInfo
from PIL import Image

SCHEMA = 1
SITE = "https://playorangecat.com"
MEDIA_DIR = "p/6c0c7c0867b05c95"
TZ = ZoneInfo("America/New_York")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# X limits used for checks
VIDEO_MAX_BYTES = 512 * 1024 * 1024
VIDEO_MAX_SEC = 140
IMAGE_MAX_BYTES = 5 * 1024 * 1024
MAX_IMAGES = 4

# Default X times (ET) when a log line gives no time. Mirrors the weekly grid:
# still 10:00, v1 at its 12:30 cross-post time, v2 10:00 (TikTok time), v4 15:00
# (TikTok time), v3 at its 18:00 cross-post time.
DEFAULT_TIMES = {"still": "10:00", "v1": "12:30", "v2": "10:00", "v4": "15:00", "v3": "18:00"}

LINE = re.compile(r"^-\s+(?:today\s+)?(today|sun|mon|tue|wed|thu|fri|sat)\s+(still|v[1-4]|trailer-[a-z])\b(.*?):\s*([^|:\s][^|:]*?\.(?:mp4|png|jpe?g))\s*\|\s*[^|]*\|\s*caption:\s*(.*?)\s*\|\s*(video|images?)\b[^|]*\|", re.I)
TIME = re.compile(r"(\d{1,2}):(\d{2})\s*(AM|PM)", re.I)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def expand_media(spec):
    """'a.png' -> [a.png]; 'pre_slide1_title / slide2_mon / slide8_sun _4x5_DATE.png' -> full names."""
    spec = spec.strip()
    if " / " not in spec:
        return [spec]
    parts = [p.strip() for p in spec.split(" / ")]
    first = parts[0]
    m = re.match(r"^(.*?)(slide\d+.*)$", first)
    prefix = m.group(1)
    last = parts[-1]
    k = last.find("_", last.find(" ")) if " " in last else -1
    if k < 0:
        # no space: the suffix starts at the "_4x5"/"_9x16"-style token
        mm = re.search(r"_\d+x\d+", last)
        if not mm:
            raise ValueError(f"can't parse multi-image spec: {spec}")
        k = mm.start()
    suffix = last[k:].replace(" ", "")
    parts[-1] = last[:k].strip()
    names = [first + suffix] + [prefix + p + suffix for p in parts[1:]]
    return names


def parse_log(path, date):
    posts = []
    section = None
    for raw in open(path, encoding="utf-8"):
        line = raw.rstrip("\n")
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        if section and section.lower().startswith("past"):
            continue  # past top performers are one-off, not part of the weekly schedule
        m = LINE.match(line)
        if not m:
            if line.startswith("- ") and "caption:" in line and "skipped" not in line:
                posts.append({"error": f"unparsed line in {os.path.basename(path)}: {line[:120]}"})
            continue
        _, slot, rest, media, caption, kind = m.groups()
        times = []
        for hh, mm, ap in TIME.findall(rest):
            h = int(hh) % 12 + (12 if ap.upper() == "PM" else 0)
            times.append(f"{h:02d}:{mm}")
        posts.append({"slot": slot.lower(), "times_in_log": times, "media": expand_media(media),
                      "caption": caption, "kind": kind.lower(), "date": date})
    return posts


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,codec_name,profile,pix_fmt,width,height:format=duration",
                          "-of", "json", path], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def media_entry(name, problems, check_urls):
    rel = f"{MEDIA_DIR}/{name}"
    path = os.path.join(REPO, rel)
    url = f"{SITE}/{rel}"
    e = {"url": url, "repo_path": rel}
    if not os.path.exists(path):
        problems.append(f"missing file: {rel}")
        e["missing"] = True
        return e, None
    ext = os.path.splitext(name)[1].lower()
    size = os.path.getsize(path)
    e.update({"bytes": size, "sha256": sha256(path)})
    if ext == ".mp4":
        p = probe(path)
        v = next((s for s in p["streams"] if s["codec_type"] == "video"), {})
        a = next((s for s in p["streams"] if s["codec_type"] == "audio"), None)
        dur = round(float(p["format"]["duration"]), 3)
        e.update({"mime": "video/mp4", "width": v.get("width"), "height": v.get("height"),
                  "duration_s": dur, "video_codec": v.get("codec_name"), "video_profile": v.get("profile"),
                  "pixel_format": v.get("pix_fmt"), "audio_codec": a.get("codec_name") if a else None})
        if v.get("codec_name") != "h264":
            problems.append(f"{name}: video codec {v.get('codec_name')} (X wants H.264)")
        if a and a.get("codec_name") != "aac":
            problems.append(f"{name}: audio codec {a.get('codec_name')} (X wants AAC)")
        if size > VIDEO_MAX_BYTES:
            problems.append(f"{name}: {size} bytes > 512 MB")
        if dur > VIDEO_MAX_SEC:
            problems.append(f"{name}: {dur}s > 140 s")
        kind = "video"
    elif ext in (".png", ".jpg", ".jpeg"):
        with Image.open(path) as im:
            fmt, (w, h) = im.format, im.size
        e.update({"mime": "image/png" if fmt == "PNG" else "image/jpeg", "width": w, "height": h})
        if fmt not in ("PNG", "JPEG"):
            problems.append(f"{name}: image format {fmt} (X wants jpg/png)")
        if size > IMAGE_MAX_BYTES:
            problems.append(f"{name}: {size} bytes > 5 MB")
        kind = "image"
    else:
        problems.append(f"{name}: unsupported extension {ext}")
        kind = None
    e["alt_text"] = None  # no alt text recorded for these posts
    if check_urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "oc-x-manifest"})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                code = r.status
        except Exception as ex:
            code, body = getattr(ex, "code", str(ex)), b""
        e["url_status"] = code
        if code != 200:
            problems.append(f"{name}: URL returned {code}")
        elif hashlib.sha256(body).hexdigest() != e["sha256"]:
            problems.append(f"{name}: hosted file differs from repo file (sha256 mismatch)")
    return e, kind


def caption_checks(pid, cap, problems, notes):
    if cap != cap.lower():
        notes.append(f"{pid}: caption is not all lowercase (kept as approved)")
    for emo in set(re.findall(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", cap)) - {"🐈"}:
        notes.append(f"{pid}: caption has emoji other than 🐈: {emo} (kept as approved)")
    tags = re.findall(r"#\w+", cap)
    if len(tags) > 2:
        notes.append(f"{pid}: caption has {len(tags)} hashtags (kept as approved)")
    if re.search(r"#2048\b", cap):
        notes.append(f"{pid}: caption uses #2048 (kept as approved)")
    if "#cat" in [t.lower() for t in tags]:
        notes.append(f"{pid}: caption uses #cat (kept as approved)")
    # X counts every emoji as 2 and every URL as 23; good enough here
    weighted = len(cap) + cap.count("🐈")
    if weighted > 280:
        problems.append(f"{pid}: caption is {weighted} characters on X (> 280)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("saturday")
    ap.add_argument("--x-log", default="/workspace/x-log")
    ap.add_argument("--times")
    ap.add_argument("--status", default="approved", choices=["approved", "draft"])
    ap.add_argument("--check-urls", action="store_true")
    ap.add_argument("--no-latest", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--tonight", help="tonight catch-up config (default tools/x_tonight/<saturday>.json if it exists)")
    a = ap.parse_args()

    start = dt.date.fromisoformat(a.saturday)
    if start.weekday() != 5:
        sys.exit(f"{a.saturday} is not a Saturday; weeks run Saturday to Friday")
    end = start + dt.timedelta(days=6)

    times_file = a.times or os.path.join(REPO, "tools", "x_times", f"{a.saturday}.json")
    times_cfg = json.load(open(times_file)) if os.path.exists(times_file) else {}

    problems, notes, posts, missing_days = [], [], [], []
    for i in range(7):
        d = start + dt.timedelta(days=i)
        lp = os.path.join(a.x_log, f"{d.isoformat()}.md")
        if not os.path.exists(lp):
            missing_days.append(d.isoformat())
            continue
        for p in parse_log(lp, d.isoformat()):
            if "error" in p:
                problems.append(p["error"]); continue
            slot = p["slot"]
            day_cfg = times_cfg.get(d.isoformat(), {})
            if slot in day_cfg:
                t, src = day_cfg[slot], "x_times"
            elif len(p["times_in_log"]) == 1:
                t, src = p["times_in_log"][0], "x-log"
            elif len(p["times_in_log"]) > 1:
                t, src = DEFAULT_TIMES[slot], "default (log lists several platform times)"
            else:
                t, src = DEFAULT_TIMES[slot], "default (log gives no time)"
            if src.startswith("default") and not (len(p["times_in_log"]) > 1 and t in p["times_in_log"]):
                if p["times_in_log"]:
                    notes.append(f"{d} {slot}: default time {t} is not one of the logged times {p['times_in_log']}")
            hh, mm = map(int, t.split(":"))
            when = dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=TZ)
            pid = f"{d.isoformat()}-{slot}"
            media, kinds = [], []
            for n in p["media"]:
                e, k = media_entry(n, problems, a.check_urls)
                media.append(e); kinds.append(k)
            if any(k == "video" for k in kinds):
                typ = "video"
                if len(media) != 1:
                    problems.append(f"{pid}: video post with {len(media)} files")
            else:
                typ = "image" if len(media) == 1 else "images"
                if len(media) > MAX_IMAGES:
                    problems.append(f"{pid}: {len(media)} images (X allows {MAX_IMAGES})")
            caption_checks(pid, p["caption"], problems, notes)
            posts.append({
                "id": pid,
                "date": d.isoformat(),
                "slot": slot,
                "scheduled_at": when.isoformat(),
                "time_source": src,
                "type": typ,
                "caption": p["caption"],
                "media": media,
            })

    for p in posts:
        p["batch"] = "week"

    tonight_posts = []
    tfile = a.tonight or os.path.join(REPO, "tools", "x_tonight", f"{start.isoformat()}.json")
    if os.path.exists(tfile):
        tc = json.load(open(tfile, encoding="utf-8"))
        drop = set(tc.get("replace_dates", []))
        posts = [p for p in posts if p["date"] not in drop]
        tdate = dt.date.fromisoformat(tc["date"])
        for tp in tc["posts"]:
            hh, mm = map(int, tp["time"].split(":"))
            when = dt.datetime(tdate.year, tdate.month, tdate.day, hh, mm, tzinfo=TZ)
            media, kinds = [], []
            for n in tp["media"]:
                e, k = media_entry(n, problems, a.check_urls)
                media.append(e); kinds.append(k)
            typ = "video" if "video" in kinds else ("image" if len(media) == 1 else "images")
            caption_checks(tp["id"], tp["caption"], problems, notes)
            tonight_posts.append({
                "id": tp["id"],
                "batch": "tonight-catchup",
                "date": tdate.isoformat(),
                "slot": tp.get("source"),
                "game": tp.get("game"),
                "scheduled_at": when.isoformat(),
                "time_source": "tonight catch-up plan",
                "type": typ,
                "caption": tp["caption"],
                "media": media,
            })
        games = [p["game"] for p in tonight_posts]
        for g1, g2, p2 in zip(games, games[1:], tonight_posts[1:]):
            if g1 == g2:
                notes.append(f"tonight: same game twice in a row before {p2['id']}")
        posts = tonight_posts + posts

    if missing_days:
        problems.append("no x-log file for: " + ", ".join(missing_days))
    posts.sort(key=lambda x: (x["scheduled_at"], x["slot"]))
    ids = [p["id"] for p in posts]
    if len(ids) != len(set(ids)):
        problems.append("duplicate post ids")
    seen = {}
    for p in posts:
        seen.setdefault(p["scheduled_at"], []).append(p["id"])
    for t, l in seen.items():
        if len(l) > 1:
            notes.append(f"same time {t}: {', '.join(l)}")

    per_day = {}
    for p in posts:
        per_day[p["date"]] = per_day.get(p["date"], 0) + 1

    for p in posts:
        for m in p["media"]:
            m.pop("url_status", None)

    tonight_doc = None
    if tonight_posts:
        tonight_doc = {
            "schema": SCHEMA,
            "platform": "x",
            "account": "@playorangecat",
            "batch": "tonight-catchup",
            "date": tonight_posts[0]["date"],
            "timezone": "America/New_York",
            "generated_at": None,
            "status": a.status,
            "post_count": len(tonight_posts),
            "posts": tonight_posts,
        }

    manifest = {
        "schema": SCHEMA,
        "platform": "x",
        "account": "@playorangecat",
        "week_start": start.isoformat(),
        "week_end": end.isoformat(),
        "timezone": "America/New_York",
        "generated_at": dt.datetime.now(TZ).replace(microsecond=0).isoformat(),
        "status": a.status,
        "post_count": len(posts),
        "posts_per_day": per_day,
        "posts_per_batch": {b: sum(1 for p in posts if p["batch"] == b) for b in ("tonight-catchup", "week")},
        "posts": posts,
        "checks": {"ok": not problems, "problems": problems, "notes": notes},
    }

    text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    if a.dry_run:
        print(text)
    else:
        wk_dir = os.path.join(REPO, "x", "weeks")
        os.makedirs(wk_dir, exist_ok=True)
        out = os.path.join(wk_dir, f"{start.isoformat()}.json")
        # keep generated_at stable if nothing else changed
        if os.path.exists(out):
            old = json.load(open(out))
            o2, n2 = dict(old), dict(manifest)
            o2.pop("generated_at"); n2.pop("generated_at")
            if o2 == n2:
                manifest["generated_at"] = old["generated_at"]
                text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        open(out, "w", encoding="utf-8").write(text)
        print("wrote", os.path.relpath(out, REPO))
        if tonight_doc is not None:
            tout = os.path.join(REPO, "x", "tonight.json")
            tonight_doc["generated_at"] = manifest["generated_at"]
            if os.path.exists(tout):
                old = json.load(open(tout, encoding="utf-8"))
                o2, n2 = dict(old), dict(tonight_doc)
                o2.pop("generated_at", None); n2.pop("generated_at", None)
                if o2 == n2:
                    tonight_doc["generated_at"] = old["generated_at"]
            tonight_doc["checks"] = {"ok": not problems, "problems": problems,
                                     "notes": [n for n in notes if n.startswith("tonight")]}
            open(tout, "w", encoding="utf-8").write(json.dumps(tonight_doc, ensure_ascii=False, indent=2) + "\n")
            print("wrote x/tonight.json")
        if not a.no_latest:
            weeks = sorted(f[:-5] for f in os.listdir(wk_dir) if re.match(r"\d{4}-\d{2}-\d{2}\.json$", f))
            if weeks[-1] == start.isoformat():
                open(os.path.join(REPO, "x", "latest.json"), "w", encoding="utf-8").write(text)
                print("wrote x/latest.json")
    print(f"{len(posts)} posts; per day: {per_day}")
    for x in problems: print("PROBLEM:", x)
    for x in notes: print("note:", x)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
