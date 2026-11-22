#!/usr/bin/env python3
"""Collect channel and per-video stats for the Toon Factory dashboard.

  python dashboard.py            # writes out/dashboard/{channels,videos,history,health}.json

Reads the posting records (published*.json) and the story files, asks the YouTube Data API
(each channel's own sign-in in secrets/) for views, likes and comments.
Each file is {"rows": [...], "meta": [...]} so the dashboard can show where the numbers came from.
history.json gains one row per channel per day, so follower counts can be charted over time.
Nothing here posts or changes anything; it only reads.
"""
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import publish

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out" / "dashboard"
IST = timezone(timedelta(hours=5, minutes=30))
NAMES = {"blockton": "Blockton", "horror": "Rules After Dark", "horror_long": "Rules After Dark",
         "history": "Wait, That Happened?", "history_long": "Wait, That Happened?"}


def clean_title(t):
    return " ".join(t.replace("#shorts", "").split())


def stories(folder):
    out = {}
    for f in (ROOT / folder).glob("[0-9]*.json"):
        d = json.loads(f.read_text())
        out[d.get("id", f.stem)] = d
    return out


def yt_stats(channel, ids):
    """viewCount/likeCount/commentCount and privacy for each video id, plus the channel's totals."""
    publish.use_channel(channel)
    yt = publish.youtube_client(scopes=publish.YT_SCOPES + [publish.YT_READ])
    stats = {}
    for i in range(0, len(ids), 50):
        r = yt.videos().list(part="statistics,status,contentDetails", id=",".join(ids[i:i + 50])).execute()
        for it in r.get("items", []):
            s = it["statistics"]
            stats[it["id"]] = {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                               "comments": int(s.get("commentCount", 0)),
                               "privacy": it["status"]["privacyStatus"]}
    ch = yt.channels().list(part="statistics,snippet", mine=True).execute()["items"][0]
    return stats, ch


def collect_youtube(now):
    videos, channels = [], []
    groups = {"horror": ["horror", "horror_long"], "history": ["history", "history_long"]}  # Blockton is stopped
    for main, members in groups.items():
        recs = []
        for c in members:
            cfg = publish.CHANNELS[c]
            state = json.loads((ROOT / cfg["state"]).read_text()) if (ROOT / cfg["state"]).exists() else {}
            eps = stories(cfg["stories"])
            for key, rec in state.get("youtube", {}).items():
                if not rec.get("id"):
                    continue  # posted by hand before publish.py, no video id recorded
                ep = key.split("#")[0]
                recs.append((c, key, ep, rec, eps.get(ep, {})))
        if not recs:
            continue
        try:
            stats, ch = yt_stats(main, [r[3]["id"] for r in recs])
        except Exception as e:  # one channel's sign-in failing shouldn't stop the rest
            print(f"{NAMES[main]}: skipped ({e})", file=sys.stderr)
            continue
        # nth upload of its UTC day on this channel (YouTube showed only the first 3)
        by_day = defaultdict(list)  # shorts and long-form are counted apart
        for c, key, ep, rec, story in recs:
            by_day[c, rec["at"][:10]].append(rec["at"])
        for c, key, ep, rec, story in recs:
            at = datetime.fromisoformat(rec["at"])
            s = stats.get(rec["id"], {"views": 0, "likes": 0, "comments": 0, "privacy": "deleted"})
            if "#" in key:
                status = "old copy, not shown"
            elif s["privacy"] != "public":
                status = s["privacy"]
            else:
                status = "live"
            videos.append({
                "channel": NAMES[c], "kind": "long" if publish.CHANNELS[c].get("long") else "short",
                "episode": key, "number": int(ep.split("_")[0]), "title": clean_title(story.get("title", ep)),
                "posted": rec["at"], "posted_ist": at.astimezone(IST).strftime("%a %d %b %H:%M"),
                "ist_hour": at.astimezone(IST).hour, "utc_day": rec["at"][:10],
                "day_slot": sorted(by_day[c, rec["at"][:10]]).index(rec["at"]) + 1,
                "age_hours": round((now - at).total_seconds() / 3600, 1),
                "views": s["views"], "likes": s["likes"], "comments": s["comments"],
                "status": status, "test": story.get("hook") or story.get("format") or "",
                "url": rec.get("url", ""),
            })
        st = ch["statistics"]
        channels.append({"channel": NAMES[main], "platform": "YouTube",
                         "followers": int(st.get("subscriberCount", 0)), "total_views": int(st.get("viewCount", 0)),
                         "videos": int(st.get("videoCount", 0))})
    return videos, channels


def collect_instagram(now):
    state = json.loads((ROOT / "published.json").read_text())
    eps = stories("stories/shorts")
    try:
        ig = publish.Instagram()
        acct = ig._check(ig.rq.get(f"{ig.base}/{ig.cfg['user_id']}", timeout=30, params={
            "fields": "username,followers_count,media_count", "access_token": ig.token}))
    except Exception as e:
        print(f"Instagram: skipped ({e})", file=sys.stderr)
        msg = str(e)
        if "missing permissions" in msg:
            msg = "The Instagram sign-in can't read the account any more (Graph API error 100/33)."
        return [], [], msg[:200]
    choices = state.get("choices", {})
    rows, insights_ok = [], True
    for key, rec in state["instagram"].items():
        if "id" not in rec:
            continue
        story = eps.get(key, {})
        m = ig._check(ig.rq.get(f"{ig.base}/{rec['id']}", timeout=30, params={
            "fields": "like_count,comments_count", "access_token": ig.token}))
        at = datetime.fromisoformat(rec["at"])
        row = {"episode": key, "series": story.get("series", ""), "title": clean_title(story.get("title", key)),
               "format": story.get("format", "classic"), "posted": rec["at"],
               "posted_ist": at.astimezone(IST).strftime("%a %d %b %H:%M"),
               "age_hours": round((now - at).total_seconds() / 3600, 1),
               "likes": m.get("like_count", 0), "comments": m.get("comments_count", 0),
               "views": None, "reach": None, "shares": None, "saved": None, "follows": None,
               "votes_a": None, "votes_b": None, "winner": "", "url": rec.get("url", "")}
        if key in choices:
            v = choices[key].get("votes", {})
            row.update(votes_a=v.get("A", 0), votes_b=v.get("B", 0), winner=choices[key].get("winner", ""))
        if insights_ok:
            r = ig.rq.get(f"{ig.base}/{rec['id']}/insights", timeout=30, params={
                "metric": "views,reach,shares,saved,follows", "access_token": ig.token})
            if r.ok:
                row.update({d["name"]: d["values"][0]["value"] for d in r.json().get("data", [])})
            else:
                insights_ok = False
        rows.append(row)
    channel = {"channel": "Blockton", "platform": "Instagram", "followers": acct.get("followers_count", 0),
               "total_views": sum(r["views"] or 0 for r in rows) if insights_ok else None,
               "videos": acct.get("media_count", 0)}
    if not insights_ok:
        print("Instagram: views/reach/follows need the instagram_manage_insights permission", file=sys.stderr)
    return rows, [channel], ""


# What each schedule should post: (name, record file, platform, posts a day). Blockton (YouTube and
# Instagram) is stopped and both long-forms are paused, so they aren't expected to post.
SCHEDULES = [("Rules After Dark Shorts", "published_horror.json", "youtube", 3),
             ("Wait, That Happened? Shorts", "published_history.json", "youtube", 3)]


def health(now, errors):
    """Is each schedule still posting? Read from the posting records only, so it works with no sign-in."""
    rows = []
    for name, file, platform, per_day in SCHEDULES:
        recs = json.loads((ROOT / file).read_text()).get(platform, {})
        times = sorted(datetime.fromisoformat(r["at"]) for k, r in recs.items() if "#" not in k)
        last = times[-1] if times else None
        week = sum(1 for t in times if now - t <= timedelta(days=7))
        hours = round((now - last).total_seconds() / 3600, 1) if last else None
        late = hours is None or hours > 24 / per_day + 12
        rows.append({"schedule": name, "per_day": per_day, "last_post": last.isoformat() if last else "",
                     "last_post_ist": last.astimezone(IST).strftime("%a %d %b %H:%M") if last else "never",
                     "hours_since": hours, "posts_7d": week, "expected_7d": 7 * per_day,
                     "state": "stalled" if late else "on schedule", "error": errors.get(name, "")})
    return rows


def write(name, rows, meta):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta}, ensure_ascii=False, indent=1) + "\n")


def main():
    now = datetime.now(timezone.utc)
    stamp = now.isoformat(timespec="seconds")
    videos, channels = collect_youtube(now)
    checks = health(now, {})  # Instagram stopped 22 Nov 2026 (account removed); collect_instagram is kept for reference
    for c in channels:
        c["collected"] = stamp
    code = {"label": "dashboard.py", "value": Path(__file__).read_text(), "type": "code", "lang": "python"}
    inputs = {"label": "Input", "value": "published*.json, stories/*/*.json, YouTube Data API v3, Instagram Graph API"}
    when = {"label": "Collected", "value": stamp}
    write("videos", videos, [code, inputs, when])
    write("channels", channels, [code, inputs, when])
    write("health", checks, [code, {"label": "Input", "value": "published*.json"}, when])
    # one row per channel per UTC day; a later run the same day replaces that day's row
    hist_path = OUT / "history.json"
    hist = json.loads(hist_path.read_text())["rows"] if hist_path.exists() else []
    day = stamp[:10]
    hist = [h for h in hist if h["date"] != day]
    hist += [{"date": day, "channel": c["channel"], "platform": c["platform"], "followers": c["followers"],
              "total_views": c["total_views"]} for c in channels]
    write("history", sorted(hist, key=lambda h: (h["date"], h["channel"], h["platform"])), [code, inputs, when])
    print(f"{len(videos)} YouTube videos, {len(channels)} channels -> {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
