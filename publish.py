#!/usr/bin/env python3
"""Post rendered shorts to YouTube and Instagram, in episode order, N per run.

  python publish.py --status                       # what's posted, what's next, what's missing
  python publish.py --dry-run                      # show what the next run would post
  python publish.py --count 3                      # post the next 3 to both platforms
  python publish.py --count 3 --platform youtube   # one platform only
  python publish.py --videos ~/Downloads           # also look for mp4s here (repeatable)
  python publish.py --mark 01-10                   # record episodes already posted by hand
  python publish.py --login youtube                # one-time browser sign-in (saves a refresh token)
  python publish.py --login instagram              # paste an Instagram token; saves it and the GitHub secret
  python publish.py --report                       # YouTube views by posting time (which slot works best)
  python publish.py --channel horror ...           # any of the above for the Rules After Dark shorts

Channels (--channel, default blockton):
  blockton      stories/shorts          youtube_token.json          published.json  (YouTube + Instagram)
  horror        stories/horror_shorts   youtube_token_horror.json   published_horror.json
  horror_long   stories/horror          youtube_token_horror.json   published_horror_long.json   (8-12 min, weekly)
  history       stories/history_shorts  youtube_token_history.json  published_history.json
  history_long  stories/history         youtube_token_history.json  published_history_long.json  (8-12 min, weekly)
Videos are read from out/<the stories folder's name>. Each YouTube channel has its own sign-in: run
--login youtube with --channel and pick that channel in Google's account chooser (a channel's shorts and
long-form share one sign-in). Long-form uploads also set the custom thumbnail (<id>_thumb.png) and put
chapter timestamps (<id>.meta.json) in the description.

Titles, descriptions and tags come from stories/shorts/<id>.json, so they always match the
episode. Each successful post is written to published.json straight away, so a crash or a
rerun never posts the same episode twice. If an episode fails or its video is missing, that
platform stops there (so episodes stay in order) and the other platform carries on.

Credentials live in secrets/ (git-ignored), never in this file:
  secrets/youtube_client_secret.json  OAuth client (Desktop app) from Google Cloud
  secrets/youtube_token.json          written by --login youtube (youtube_token_horror.json for --channel horror)
  secrets/instagram.json              {"user_id": "...", "access_token": "..."}  (written by --login instagram)
                                      optional: "api_version", "caption_tags"
"""
import argparse
import getpass
import json
import re
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STORIES = ROOT / "stories" / "shorts"
SECRETS = ROOT / "secrets"
STATE = ROOT / "published.json"
PLATFORMS = ("youtube", "instagram")
VIDEOS = ROOT / "out" / "shorts"
YT_TOKEN = "youtube_token.json"
CH_FLAG = ""  # " --channel horror" in hints when not the default channel

CHANNELS = {
    "blockton": {"stories": "stories/shorts", "videos": "out/shorts", "token": "youtube_token.json",
                 "state": "published.json", "platforms": PLATFORMS},
    "horror": {"stories": "stories/horror_shorts", "videos": "out/horror_shorts", "token": "youtube_token_horror.json",
               "state": "published_horror.json", "platforms": ("youtube",)},
    "horror_long": {"stories": "stories/horror", "videos": "out/horror", "token": "youtube_token_horror.json",
                    "state": "published_horror_long.json", "platforms": ("youtube",), "long": True},
    "history": {"stories": "stories/history_shorts", "videos": "out/history_shorts", "token": "youtube_token_history.json",
                "state": "published_history.json", "platforms": ("youtube",), "category": "27"},
    "history_long": {"stories": "stories/history", "videos": "out/history", "token": "youtube_token_history.json",
                     "state": "published_history_long.json", "platforms": ("youtube",), "long": True, "category": "27"},
}
LONG = False  # long-form channel: watch URL, custom thumbnail, chapters


def use_channel(name):
    """Point the module at one channel's stories, videos, sign-in and posting record."""
    global STORIES, VIDEOS, YT_TOKEN, STATE, CH_FLAG, LONG, YT_CATEGORY
    c = CHANNELS[name]
    CH_FLAG = "" if name == "blockton" else f" --channel {name}"
    STORIES, VIDEOS, STATE = ROOT / c["stories"], ROOT / c["videos"], ROOT / c["state"]
    YT_TOKEN = c["token"]
    LONG = c.get("long", False)
    YT_CATEGORY = c.get("category", "1")  # 1 Film & Animation, 27 Education
    return c["platforms"]

YT_SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
YT_READ = "https://www.googleapis.com/auth/youtube.readonly"  # for --report only
YT_CATEGORY = "1"  # Film & Animation
IG_DEFAULT_VERSION = "v23.0"
IG_REFRESH_AFTER_DAYS = 30  # long-lived tokens last 60 days; refresh well before that


# ---------------------------------------------------------------- episodes and state

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def episodes():
    """Story dicts in episode order (file name order: 01_, 02_, ...)."""
    out = []
    # numeric order, so 100_ comes after 99_ (plain name order would put it before 11_)
    for f in sorted(STORIES.glob("[0-9]*.json"), key=lambda f: (int(re.match(r"\d+", f.name).group()), f.name)):
        if f.name.startswith("00_"):  # 00_test.json etc. are engine tests, never posted
            continue
        d = json.loads(f.read_text())
        d.setdefault("id", f.stem)
        out.append(d)
    return out


def load_state():
    if STATE.exists():
        s = json.loads(STATE.read_text())
    else:
        s = {}
    for p in PLATFORMS:
        s.setdefault(p, {})
    return s


def save_state(s):
    tmp = STATE.with_suffix(".json.part")
    tmp.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(STATE)


def find_video(ep_id, dirs):
    for d in dirs:
        p = d / f"{ep_id}.mp4"
        if p.exists():
            return p
    return None


def hashtags(tags, drop=()):
    return " ".join("#" + t.replace(" ", "") for t in tags if t not in drop)


def chapters_text(video):
    """YouTube chapters ("0:00 Intro" ...) from the <id>.meta.json the renderer writes next to the video."""
    meta = video.with_suffix(".meta.json") if video else None
    if not meta or not meta.exists():
        return ""
    ch = json.loads(meta.read_text()).get("chapters") or []
    if len(ch) < 3:  # YouTube needs 3+ chapters, the first at 0:00
        return ""
    return "\n".join(f"{int(t // 60)}:{int(t % 60):02d} {name}" for t, name in ch)


def youtube_meta(ep, video=None):
    title = ep.get("title", ep["id"])
    if len(title) > 100:  # YouTube's hard limit
        title = title[:99].rstrip() + "…"
    desc = "\n\n".join(x for x in (ep.get("comment_prompt", ""), ep.get("description", ""), chapters_text(video),
                                     hashtags(ep.get("tags", []))) if x).strip()
    return title, desc, ep.get("tags", [])


def hosted_video_url(name):
    """On GitHub Actions: a signed, few-minutes download link to `name` on the release in $VIDEO_RELEASE."""
    tag, repo, tok = os.environ.get("VIDEO_RELEASE"), os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GH_TOKEN")
    if not (tag and repo and tok):
        return None
    import requests
    h = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
    rel = requests.get(f"https://api.github.com/repos/{repo}/releases/tags/{tag}", headers=h, timeout=30)
    rel.raise_for_status()
    page = 1
    while True:
        r = requests.get(f"https://api.github.com/repos/{repo}/releases/{rel.json()['id']}/assets",
                         headers=h, params={"per_page": 100, "page": page}, timeout=30)
        r.raise_for_status()
        hit = [a for a in r.json() if a["name"] == name]
        if hit or len(r.json()) < 100:
            break
        page += 1
    if not hit:
        return None
    r = requests.get(hit[0]["url"], headers={**h, "Accept": "application/octet-stream"},
                     allow_redirects=False, timeout=30)
    return r.headers.get("Location")


def instagram_caption(ep, footer=""):
    # Match the reels the user posted by hand, which do far better than long captions:
    # one line, the premise as the title, no emoji, then two tags. e.g.
    # "In this town, dogs can talk #roblox #story". Override the tags with "caption_tags" in instagram.json.
    title = ep.get("title", ep["id"]).replace("#shorts", "")
    title = re.sub(r"[\U0001F000-\U0001FFFF\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]", "", title)
    title = re.sub(r"\s+", " ", title).strip()
    tags = footer or "#roblox #story"
    # "you decide" Part 1s add a short ask ("Comment A or B") so viewers know their comment counts
    return re.sub(r"\s+", " ", f"{title} {ep.get('ig_ask', '')} {tags}").strip()[:2200]


# ---------------------------------------------------------------- YouTube

def youtube_client(interactive=False, scopes=None, fresh=False):
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        sys.exit("YouTube needs: pip install google-api-python-client google-auth-oauthlib")
    secret = SECRETS / "youtube_client_secret.json"
    token = SECRETS / YT_TOKEN
    scopes = scopes or YT_SCOPES
    creds = Credentials.from_authorized_user_file(str(token)) if token.exists() and not fresh else None
    if creds and not set(scopes) <= set(creds.scopes or []):
        if not interactive:
            raise RuntimeError(f"YouTube sign-in lacks a needed permission; run: python publish.py --login youtube{CH_FLAG}")
        creds = None
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception as e:
            if not interactive:
                raise RuntimeError(f"YouTube token refresh failed ({e}); run: python publish.py --login youtube{CH_FLAG}")
            creds = None
    if not creds or not creds.valid:
        if not interactive:
            raise RuntimeError(f"no YouTube sign-in yet; run: python publish.py --login youtube{CH_FLAG}")
        if not secret.exists():
            sys.exit(f"missing {secret.relative_to(ROOT)} (OAuth client, type Desktop app, from Google Cloud)")
        flow = InstalledAppFlow.from_client_secrets_file(str(secret), scopes)
        creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    SECRETS.mkdir(exist_ok=True)
    token.write_text(creds.to_json())
    token.chmod(0o600)
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def youtube_upload(yt, ep, video, privacy):
    """Upload and publish immediately. Never uses YouTube's scheduled publishing."""
    from googleapiclient.http import MediaFileUpload
    title, desc, tags = youtube_meta(ep, video)
    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
    body = {
        "snippet": {"title": title, "description": desc, "tags": tags, "categoryId": YT_CATEGORY},
        "status": status,
    }
    media = MediaFileUpload(str(video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk(num_retries=5)
    st = resp.get("status", {})
    out = {"id": resp["id"], "url": f"https://youtube.com/{'watch?v=' if LONG else 'shorts/'}{resp['id']}",
           "privacy": st.get("privacyStatus", privacy)}
    thumb = video.with_name(f"{ep['id']}_thumb.png")
    if LONG and thumb.exists():
        # custom thumbnails need a phone-verified channel; the video is already up, so a refusal only warns
        try:
            yt.thumbnails().set(videoId=resp["id"], media_body=MediaFileUpload(str(thumb), mimetype="image/png")).execute()
            out["thumbnail"] = True
        except Exception as e:
            print(f"(custom thumbnail not set: {str(e)[:200]}; verify the channel's phone number in YouTube Studio)",
                  end=" ")
    return out


# ---------------------------------------------------------------- Instagram

def _requests():
    try:
        import requests
        return requests
    except ImportError:
        sys.exit("Instagram needs: pip install requests")


class Instagram:
    def __init__(self):
        self.path = SECRETS / "instagram.json"
        if not self.path.exists():
            raise RuntimeError(f"missing {self.path.relative_to(ROOT)}: "
                               '{"user_id": "...", "access_token": "..."}')
        self.cfg = json.loads(self.path.read_text())
        for k in ("user_id", "access_token"):
            if not self.cfg.get(k):
                raise RuntimeError(f"secrets/instagram.json has no {k}")
        self.rq = _requests()
        self.ver = self.cfg.get("api_version", IG_DEFAULT_VERSION)
        # Meta's dashboard hands out IG... tokens (graph.instagram.com) or EAA... ones (graph.facebook.com)
        self.host = self.cfg.get("host") or ig_host(self.token)
        self.base = f"https://{self.host}/{self.ver}"
        self.maybe_refresh_token()

    @property
    def token(self):
        return self.cfg["access_token"]

    def _check(self, r):
        try:
            data = r.json()
        except ValueError:
            data = {"raw": r.text[:300]}
        if r.status_code >= 400 or "error" in data:
            err = data.get("error", data)
            raise RuntimeError(f"Instagram API {r.status_code}: {err}")
        return data

    def maybe_refresh_token(self):
        """Long-lived tokens last 60 days. Swap for a fresh one every ~30 days."""
        last = self.cfg.get("token_refreshed_at")
        if self.host == "graph.facebook.com":  # EAA tokens can't be refreshed this way; warn before they lapse
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(last)).days if last else 0
            if age >= 45:
                msg = (f"Instagram token is {age} days old and lapses at about 60: generate a new one in the Meta "
                       "dashboard, put it in secrets/instagram_token.txt and run python publish.py --login instagram")
                print(f"::warning::{msg}" if os.environ.get("GITHUB_ACTIONS") else f"  instagram: {msg}")
            return
        if last:
            age = datetime.now(timezone.utc) - datetime.fromisoformat(last)
            if age.days < IG_REFRESH_AFTER_DAYS:
                return
        r = self.rq.get("https://graph.instagram.com/refresh_access_token",
                        params={"grant_type": "ig_refresh_token", "access_token": self.token}, timeout=30)
        try:
            data = self._check(r)
        except RuntimeError as e:
            if not last:  # a brand-new token (under 24h old) can't be refreshed yet; that's fine
                print(f"  instagram: token not refreshed yet ({e}); will retry next run")
                return
            raise
        self.cfg["access_token"] = data["access_token"]
        self.cfg["token_refreshed_at"] = now()
        self.path.write_text(json.dumps(self.cfg, indent=2) + "\n")
        self.path.chmod(0o600)
        print(f"  instagram: token refreshed, valid ~{data.get('expires_in', 0) // 86400} more days")

    def upload_reel(self, ep, video):
        cap = instagram_caption(ep, self.cfg.get("caption_tags", ""))
        uid = self.cfg["user_id"]
        url = hosted_video_url(video.name)
        if url:
            # On GitHub Actions rupload.facebook.com rejects every upload ("ProcessingFailedError", bytes or
            # file_url) though the same upload works from the Mac, so there Instagram is handed a signed
            # ~1 hour link to the release asset instead, and fetches the video itself.
            print("    (sending Instagram a link to the release video)", flush=True)
            r = self.rq.post(f"{self.base}/{uid}/media", timeout=60, data={
                "media_type": "REELS", "video_url": url, "caption": cap,
                "share_to_feed": "true", "access_token": self.token,
                "thumb_offset": str(self.cfg.get("thumb_offset_ms", 2000))})
            cid = self._check(r)["id"]
        else:
            data = video.read_bytes()  # whole body in one go: a streamed file comes back "ProcessingFailedError"
            # 1. container for a resumable upload
            r = self.rq.post(f"{self.base}/{uid}/media", timeout=60, data={
                "media_type": "REELS", "upload_type": "resumable", "caption": cap,
                "share_to_feed": "true", "access_token": self.token,
                # cover frame: the videos fade in from black, so frame 0 makes a black cover
                "thumb_offset": str(self.cfg.get("thumb_offset_ms", 2000))})
            cid = self._check(r)["id"]
            # 2. send the bytes
            r = self.rq.post(f"https://rupload.facebook.com/ig-api-upload/{self.ver}/{cid}", data=data,
                             timeout=600, headers={"Authorization": f"OAuth {self.token}",
                                                   "offset": "0", "file_size": str(len(data))})
            self._check(r)
        # 3. wait for Instagram to process it
        deadline = time.time() + 15 * 60
        while True:
            try:
                r = self.rq.get(f"{self.base}/{cid}", timeout=60,
                                params={"fields": "status_code,status", "access_token": self.token})
                st = self._check(r)
            except Exception as e:  # a slow or dropped answer while polling: just ask again
                if time.time() > deadline:
                    raise
                print(f"    (status check hiccup, retrying: {str(e)[:120]})", flush=True)
                time.sleep(15)
                continue
            code = st.get("status_code")
            if code == "FINISHED":
                break
            if code in ("ERROR", "EXPIRED"):
                raise RuntimeError(f"Instagram processing {code}: {st.get('status')}")
            if time.time() > deadline:
                raise RuntimeError(f"Instagram still processing after 15 min (container {cid})")
            time.sleep(10)
        # 4. publish
        r = self.rq.post(f"{self.base}/{uid}/media_publish", timeout=60,
                         data={"creation_id": cid, "access_token": self.token})
        mid = self._check(r)["id"]
        link = None
        try:
            r = self.rq.get(f"{self.base}/{mid}", timeout=30,
                            params={"fields": "permalink", "access_token": self.token})
            link = self._check(r).get("permalink")
        except Exception:
            pass
        return {"id": mid, "url": link}


# ---------------------------------------------------------------- commands

# ---------------------------------------------------------------- "you decide" episodes
# Instagram runs as one vote chain. A reel with "choices" ({"A": .., "B": ..}) ends on a choice and asks for
# comments. The next part exists twice, one file per branch, each with "choice_of": "<vote id>" and "branch":
# "A" or "B". The vote id is the voting reel's own id, or its "vote" field when both branches of a part ask
# the same next question (Part 2a/2b of a 3-part story share "vote": "NN_slug_2", and Part 3a/3b point to it).
# Once the voting reel has been up on Instagram for CHOICE_WAIT_H hours, the comments are counted (one vote
# per account) and the winner is saved in state["choices"]; only that branch is ever posted, on every platform.
# Instagram posts nothing else: one reel a day at 21:00 IST, the winning next part, or a new story's Part 1
# once the last one has finished, so each vote runs about 24h. YouTube gets the same reels after Instagram.
CHOICE_WAIT_H = 12  # at least this long before counting; with one slot a day it's ~24h in practice


def parse_vote(text, options):
    """'A', 'b!', 'option A', 'A 100%', or the option's own words ('open it') -> 'A'/'B'; anything else -> None."""
    t = re.sub(r"\s+", " ", text.lower()).strip()
    m = re.match(r"^[^a-z0-9]*(?:option |team |choice |vote )?([ab])(?![a-z0-9'])(.*)$", t)
    rest = m.group(2) if m else ""
    if m and not re.match(r"\s*(or|and|vs)\b", rest) and (
            len(rest.split()) <= 3 or re.match(r"\s*([^a-z0-9\s]|because|cuz|bc|for sure|obviously|all the way)", rest)):
        return m.group(1).upper()
    hits = [k for k, label in options.items() if label and label.lower() in t]
    return hits[0] if len(hits) == 1 else None


def count_votes(ig, media_id, options):
    votes, seen = {"A": 0, "B": 0}, set()
    url = f"{ig.base}/{media_id}/comments"
    params = {"fields": "text,username", "limit": 50, "access_token": ig.token}
    while url:
        d = ig._check(ig.rq.get(url, params=params, timeout=30))
        params = None  # the "next" link carries them
        for c in d.get("data", []):
            who = c.get("username") or c.get("id")
            v = parse_vote(c.get("text", ""), options)
            if v and who not in seen:
                seen.add(who)
                votes[v] += 1
        url = d.get("paging", {}).get("next")
    return votes


def hours_since(iso):
    at = datetime.fromisoformat(iso)
    return (datetime.now(timezone.utc) - at.replace(tzinfo=at.tzinfo or timezone.utc)).total_seconds() / 3600


def vote_id(ep):
    return ep.get("vote") or ep["id"]


def is_chain(ep):
    return ep.get("format") == "choice" or bool(ep.get("choice_of"))


def open_votes(eps, state):
    """Vote ids whose question is up on Instagram and still undecided (and that have a next part to post)."""
    asked = {e.get("choice_of") for e in eps if e.get("choice_of")}
    decided = state.get("choices", {})
    return {vote_id(e) for e in eps if e.get("choices") and e["id"] in state["instagram"]
            and vote_id(e) in asked and vote_id(e) not in decided}


def decide_choices(eps, state):
    """Count the votes on every question that has been on Instagram long enough and record the winner."""
    decided = state.setdefault("choices", {})
    for key in open_votes(eps, state):
        ep = next(e for e in eps if e.get("choices") and vote_id(e) == key and e["id"] in state["instagram"])
        rec = state["instagram"][ep["id"]]
        if hours_since(rec["at"]) < CHOICE_WAIT_H:
            continue
        options = ep["choices"]
        votes = {"A": 0, "B": 0}
        if rec.get("id"):
            try:
                votes = count_votes(Instagram(), rec["id"], options)
            except Exception as e:
                print(f"  couldn't read the comments on {ep['id']} ({e}); trying again next run", file=sys.stderr)
                continue
        default = ep.get("choice_default", "A")
        winner = default if votes["A"] == votes["B"] else max(votes, key=votes.get)
        decided[key] = {"winner": winner, "votes": votes, "at": now()}
        save_state(state)
        # stderr: --needed's stdout is read as a list of episode ids
        print(f"  {ep['id']}: viewers chose {winner} ({options.get(winner, '')}), votes A {votes['A']} / B {votes['B']}",
              file=sys.stderr)


def eligible(ep, platform, state, eps):
    if ep["id"] in state[platform]:
        return False
    old = state[platform].get(ep["id"] + "#1")
    if old and not old.get("hidden"):
        return False  # a re-post of a short YouTube never showed waits until the old copy is private
    if platform != "instagram" and is_chain(ep) and ep["id"] not in state["instagram"]:
        return False  # "you decide" reels go up on Instagram first, where the votes are
    key = ep.get("choice_of")
    if not key:
        return True
    asked = any(e.get("choices") and vote_id(e) == key and e["id"] in state[platform] for e in eps)
    if not asked or any(e.get("choice_of") == key and e["id"] in state[platform] for e in eps):
        return False  # the question isn't up here yet, or a branch already went up
    return state.get("choices", {}).get(key, {}).get("winner") == ep.get("branch")


def pick(platform, eps, state):
    """Every episode that could go up next on a platform, in posting order.

    Episode order, except that a branch waits for its vote. Instagram is one "you decide" chain: nothing
    while a vote is open, then the winning branch, or the next story's Part 1; one reel at a time."""
    ready = [e for e in eps if eligible(e, platform, state, eps)]
    if platform != "instagram":
        return ready
    if open_votes(eps, state):
        return []
    chain = [e for e in ready if is_chain(e)]
    # the next part of a running story first; then new stories by "ig_order" (if set), then file order
    return sorted(chain, key=lambda e: (not e.get("choice_of"), e.get("ig_order", 99)))[:1]


def queue(platform, eps, state, dirs, count):
    """The next `count` episodes for a platform (see pick), stopping at the first missing video."""
    todo, missing = [], None
    for ep in pick(platform, eps, state):
        v = find_video(ep["id"], dirs)
        if v is None:
            missing = ep["id"]
            break
        todo.append((ep, v))
        if len(todo) >= count:
            break
    return todo, missing


def posted_within(state, platform, hours):
    """True if something went up on this platform in the last `hours` (guards late or duplicate cron runs)."""
    if not hours:
        return False
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    for rec in state[platform].values():
        try:
            at = datetime.fromisoformat(rec["at"])
        except (KeyError, ValueError):
            continue
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        if at > cutoff:
            return True
    return False


IST = timezone(timedelta(hours=5, minutes=30))


def posted_last_day(state, platform):
    """How many posts went up on this platform so far today, UTC (manual marks and reposts excluded).

    YouTube shows about 3 Shorts per channel per UTC day: on both channels the 4th and later of a UTC day got
    0-60 views while the first 3 got 600-1,400 (11-17 Nov). So "a day" here is a UTC day (05:30-05:29 IST).
    Records kept for videos that were re-posted ("<id>#1") still count: they were uploads that day."""
    today = datetime.now(timezone.utc).date()
    n = 0
    for rec in state[platform].values():
        if rec.get("manual") or rec.get("repost"):
            continue
        try:
            at = datetime.fromisoformat(rec["at"])
        except (KeyError, ValueError):
            continue
        n += (at.replace(tzinfo=at.tzinfo or timezone.utc).astimezone(timezone.utc).date() == today)
    return n


def slots_due(spec, now=None):
    """How many of this UTC day's posting times have come round. Times are written in India time.

    The UTC day runs 05:30 IST to 05:29 IST the next morning, so "10:00,15:00,02:30" means 10:00 and 15:00 IST,
    then 02:30 IST the following night. A spec can name other times for given UTC dates after a ";":
    "10:00,15:00,20:00;11-19=10:00,15:00,02:30" (on UTC 19 Nov, the third post is at 02:30 IST on the 20th)."""
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    default, *special = [x.strip() for x in spec.split(";")]
    times = default
    for x in special:
        day, _, t = x.partition("=")
        if day.strip() == now.strftime("%m-%d"):
            times = t
    mins = now.hour * 60 + now.minute
    n = 0
    for x in times.split(","):
        x = x.strip()
        if x:
            h, m = (int(v) for v in x.split(":"))
            n += (h * 60 + m - 330) % 1440 <= mins  # IST -> minutes into the UTC day
    return n


def allowance(state, platform, a):
    """How many this run may post on a platform, and why none if 0 (the scheduled-run guards)."""
    if posted_within(state, platform, a.min_gap):
        return 0, f"already posted in the last {a.min_gap:g}h"
    n, today = a.count, posted_last_day(state, platform)
    if a.max_per_day:
        n = min(n, a.max_per_day - today)
        if n <= 0:
            return 0, f"already {today} posts today, IST (cap {a.max_per_day})"
    if a.slots:
        # one post per time slot that has arrived; a run that was skipped is made up by the next one
        due = slots_due(a.slots)
        n = min(n, due - today)
        if n <= 0:
            return 0, f"{today} posted today and {due} of today's slots ({a.slots} IST) have come round"
    return n, ""


def ig_host(token):
    return "graph.facebook.com" if token.startswith("EAA") else "graph.instagram.com"


def instagram_login(ig_id=""):
    """Save a token from the Meta app dashboard to secrets/instagram.json and the INSTAGRAM_JSON GitHub secret."""
    rq = _requests()
    tok_file = SECRETS / "instagram_token.txt"
    tok = tok_file.read_text() if tok_file.exists() else ""
    if tok.strip():
        print(f"Using the token in {tok_file.relative_to(ROOT)}")
    else:
        print("Paste the Instagram access token from the Meta app dashboard (it won't show as you paste), then Enter.")
        tok = getpass.getpass("token: ")
    # drop whitespace, quotes, a "Bearer " prefix and the terminal's paste markers
    tok = "".join(tok.replace("\x1b[200~", "").replace("\x1b[201~", "").split()).strip("'\"")
    tok = tok[len("Bearer"):] if tok.lower().startswith("bearer") else tok
    if not tok:
        sys.exit("no token given")
    host = ig_host(tok)
    if host == "graph.facebook.com":
        # these tokens can't look up their own account, so it needs the account ID shown in the token dialog
        ig_id = ig_id or input("Instagram account ID (the number under the account name in the token dialog): ")
        if not ig_id.strip().isdigit():
            sys.exit("that's not an account ID")
        r = rq.get(f"https://{host}/{IG_DEFAULT_VERSION}/{ig_id.strip()}", timeout=30,
                   params={"fields": "id,username", "access_token": tok})
    else:
        r = rq.get(f"https://{host}/{IG_DEFAULT_VERSION}/me", timeout=30,
                   params={"fields": "user_id,username,account_type", "access_token": tok})
    me = r.json() if r.headers.get("content-type", "").startswith(("application/json", "text/javascript")) else {}
    if r.status_code >= 400 or "error" in me or not me:
        sys.exit(f"Instagram didn't accept that token: {me.get('error', {}).get('message') or r.text[:200]}")
    path = SECRETS / "instagram.json"
    cfg = json.loads(path.read_text()) if path.exists() else {}
    cfg.update(user_id=str(me.get("user_id") or me["id"]), access_token=tok, token_refreshed_at=now(), host=host)
    SECRETS.mkdir(exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2) + "\n")
    path.chmod(0o600)
    if tok_file.exists():
        tok_file.unlink()  # it now lives in instagram.json; don't keep a second copy
    print(f"Instagram sign-in saved to secrets/instagram.json for @{me.get('username')}"
          + (f" ({me['account_type'].lower()} account)" if me.get("account_type") else ""))
    if not shutil.which("gh"):
        print("To let GitHub Actions post too, run: gh secret set INSTAGRAM_JSON < secrets/instagram.json")
        return
    p = subprocess.run(["gh", "secret", "set", "INSTAGRAM_JSON"], input=path.read_text(), text=True, cwd=ROOT,
                       capture_output=True)
    print("Also saved as the INSTAGRAM_JSON GitHub secret, so the scheduled runs can post." if p.returncode == 0
          else f"Couldn't set the GitHub secret ({p.stderr.strip()}); run: gh secret set INSTAGRAM_JSON < secrets/instagram.json")


def parse_range(spec, eps):
    ids = [e["id"] for e in eps]
    picked = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part and part.replace("-", "").isdigit():
            lo, hi = (int(x) for x in part.split("-"))
            picked |= {i for i in ids if lo <= int(i.split("_")[0]) <= hi}
        elif part.isdigit():
            picked |= {i for i in ids if int(i.split("_")[0]) == int(part)}
        elif part in ids:
            picked.add(part)
        else:
            sys.exit(f"--mark: don't recognise '{part}'")
    return [i for i in ids if i in picked]


def cmd_status(eps, state, dirs, platforms=PLATFORMS):
    have = sum(1 for e in eps if find_video(e["id"], dirs))
    print(f"{len(eps)} episodes, {have} with a rendered video in: " + ", ".join(str(d) for d in dirs))
    for p in platforms:
        done = [e["id"] for e in eps if e["id"] in state[p]]
        nxt = next((e["id"] for e in pick(p, eps, state)), None)
        print(f"  {p:9s} posted {len(done):3d}/{len(eps)}   next: {nxt or '-'}"
              + ("" if not nxt or find_video(nxt, dirs) else "  (video missing)"))


def cmd_report(state, min_age_h=48):
    """Average YouTube views per posting hour (local time), for videos old enough to compare."""
    yt = youtube_client(scopes=YT_SCOPES + [YT_READ])
    posted = {k: v for k, v in state["youtube"].items() if v.get("id")}
    if not posted:
        print("nothing posted through publish.py yet")
        return
    ids = [v["id"] for v in posted.values()]
    stats = {}
    for i in range(0, len(ids), 50):
        r = yt.videos().list(part="statistics,status", id=",".join(ids[i:i + 50])).execute()
        for it in r.get("items", []):
            stats[it["id"]] = (int(it["statistics"].get("viewCount", 0)), it["status"]["privacyStatus"])
    nowdt = datetime.now(timezone.utc)
    slots = {}
    print(f"{'episode':24s} {'posted (local)':16s} {'age':>6s} {'views':>7s}")
    for ep_id, v in sorted(posted.items(), key=lambda kv: kv[1].get("publish_at", kv[1]["at"])):
        at = datetime.fromisoformat(v.get("publish_at", v["at"]))
        age_h = (nowdt - at).total_seconds() / 3600
        if age_h < 0:
            continue  # scheduled, not out yet
        views, privacy = stats.get(v["id"], (0, "missing"))
        local = at.astimezone()
        flag = "" if privacy == "public" else f"  [{privacy}]"
        print(f"{ep_id:24s} {local:%a %d %b %H:%M}  {age_h:5.0f}h {views:7d}{flag}")
        if age_h >= min_age_h and privacy == "public":
            slots.setdefault(local.hour, []).append(views)
    if not slots:
        print(f"\nno public videos older than {min_age_h}h yet; check back later")
        return
    print(f"\naverage views by posting hour (public videos at least {min_age_h}h old):")
    for h, vs in sorted(slots.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])):
        print(f"  {h:02d}:00  {sum(vs) / len(vs):8.0f}  ({len(vs)} videos)")


def cmd_ig_report(eps, state):
    """Likes and comments per reel (plus views, reach, shares, saves and follows once the token has the
    insights permission), averaged per story `format` so the 61+ formats can be compared."""
    ig = Instagram()
    by_id = {e["id"]: e for e in eps}
    rows, insights_ok = [], True
    for ep_id, rec in state["instagram"].items():
        if rec.get("manual") or "id" not in rec or ep_id not in by_id:
            continue
        m = ig._check(ig.rq.get(f"{ig.base}/{rec['id']}", timeout=30, params={
            "fields": "like_count,comments_count", "access_token": ig.token}))
        row = {"ep": ep_id, "format": by_id[ep_id].get("format", "classic"),
               "likes": m.get("like_count", 0), "comments": m.get("comments_count", 0)}
        if insights_ok:
            r = ig.rq.get(f"{ig.base}/{rec['id']}/insights", timeout=30, params={
                "metric": "views,reach,shares,saved,follows", "access_token": ig.token})
            if r.ok:
                row.update({d["name"]: d["values"][0]["value"] for d in r.json().get("data", [])})
            else:
                insights_ok = False
        rows.append(row)
    cols = ["likes", "comments"] + (["views", "reach", "shares", "saved", "follows"] if insights_ok else [])
    print(f"{'episode':28} {'format':10} " + " ".join(f"{c:>8}" for c in cols))
    for r in rows:
        print(f"{r['ep']:28} {r['format']:10} " + " ".join(f"{r.get(c, 0):>8}" for c in cols))
    print("\naverage per reel, by format:")
    for f in dict.fromkeys(r["format"] for r in rows):
        g = [r for r in rows if r["format"] == f]
        avg = {c: sum(r.get(c, 0) for r in g) / len(g) for c in cols}
        extra = f"  follows per 1k reach {1000 * avg['follows'] / avg['reach']:.1f}" if insights_ok and avg.get("reach") else ""
        print(f"  {f:10} n={len(g):<3} " + " ".join(f"{c} {avg[c]:.1f}" for c in cols) + extra)
    if not insights_ok:
        print("\n(views, reach, saves and follows need the instagram_manage_insights permission on the token)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--count", type=int, default=3, help="episodes to post per platform this run (default 3)")
    ap.add_argument("--channel", choices=tuple(CHANNELS), default="blockton")
    ap.add_argument("--platform", type=str.lower, choices=PLATFORMS + ("both",), default="both")
    ap.add_argument("--videos", action="append", default=[], help="extra folder to look for <id>.mp4 in")
    ap.add_argument("--privacy", choices=("public", "unlisted", "private"), default="public",
                    help="YouTube privacy (unaudited API projects are forced to private anyway)")
    ap.add_argument("--dry-run", action="store_true", help="print what would be posted, post nothing")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--mark", metavar="EPISODES", help="record as already posted, e.g. 01-10 or 3,5,07_steps_age")
    ap.add_argument("--login", choices=("youtube", "instagram"), help="one-time sign-in")
    ap.add_argument("--ig-id", default="", help="with --login instagram and an EAA token: the Instagram account ID")
    ap.add_argument("--report", action="store_true", help="YouTube views grouped by posting hour")
    ap.add_argument("--ig-report", action="store_true", help="Instagram reels grouped by story format (61+ test)")
    ap.add_argument("--min-gap", type=float, default=0, metavar="HOURS",
                    help="skip a platform that already got a post in the last HOURS (for scheduled runs)")
    ap.add_argument("--max-per-day", type=int, default=0, metavar="N",
                    help="post only up to N per platform per day, India time (for scheduled runs; 0 = no cap)")
    ap.add_argument("--slots", default="", metavar="HH:MM,...[;MM-DD=HH:MM,...]",
                    help="posting times (India time) for each UTC day; post only while fewer than the slots passed so far")
    ap.add_argument("--needed", action="store_true",
                    help="print the episode ids the next run would post (used by CI to fetch videos)")
    a = ap.parse_args()

    allowed = use_channel(a.channel)
    eps = episodes()
    state = load_state()
    dirs = [VIDEOS] + [Path(v).expanduser().resolve() for v in a.videos]
    platforms = allowed if a.platform == "both" else (a.platform,)
    if not set(platforms) <= set(allowed):
        sys.exit(f"--channel {a.channel} posts to {', '.join(allowed)} only")

    if a.login == "instagram":
        instagram_login(a.ig_id)
        return
    if a.login:
        # always a new sign-in: re-running --login is how an expiring sign-in gets replaced
        yt = youtube_client(interactive=True, scopes=YT_SCOPES + [YT_READ], fresh=True)
        ch = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
        print(f"YouTube sign-in saved to secrets/{YT_TOKEN}"
              + (f" for the channel \"{ch[0]['snippet']['title']}\"" if ch else ""))
        return
    if a.needed:
        need = []
        for p in platforms:
            if p == "instagram" and not (SECRETS / "instagram.json").exists():
                continue
            n, _ = allowance(state, p, a)
            if n <= 0:
                continue
            if p == "instagram":
                decide_choices(eps, state)
            need += [e["id"] for e in pick(p, eps, state)][:n]
        print("\n".join(dict.fromkeys(need)))
        return
    if a.ig_report:
        cmd_ig_report(eps, state)
        return
    if a.report:
        try:
            cmd_report(state)
        except RuntimeError as e:
            sys.exit(str(e))
        return
    if a.status:
        cmd_status(eps, state, dirs, allowed)
        return
    if a.mark:
        for ep_id in parse_range(a.mark, eps):
            for p in platforms:
                state[p].setdefault(ep_id, {"at": now(), "manual": True})
            print(f"marked {ep_id} as posted on {', '.join(platforms)}")
        save_state(state)
        return

    failed = False
    for p in platforms:
        count, why = allowance(state, p, a)
        if count <= 0:
            print(f"{p}: {why}; skipping this run")
            continue
        if p == "instagram" and (SECRETS / "instagram.json").exists():
            decide_choices(eps, state)
        todo, missing = queue(p, eps, state, dirs, count)
        print(f"{p}: {len(todo)} to post" + (f"; stops before {missing} (no {missing}.mp4 found)"
                                               if missing and len(todo) < a.count else ""))
        if a.dry_run:
            for ep, v in todo:
                title = youtube_meta(ep, v)[0] if p == "youtube" else instagram_caption(ep).split("\n")[0]
                print(f"  {ep['id']}  {title}\n    {v}")
            continue
        if not todo:
            continue
        if p == "instagram" and not (SECRETS / "instagram.json").exists():
            print("  instagram: not set up yet (no secrets/instagram.json); skipping")
            continue
        try:
            client = youtube_client() if p == "youtube" else Instagram()
        except Exception as e:
            print(f"  {p}: can't connect: {e}")
            failed = True
            continue
        for ep, v in todo:
            print(f"  {ep['id']} ...", end=" ", flush=True)
            try:
                if p == "youtube":
                    res = youtube_upload(client, ep, v, a.privacy)
                else:
                    res = client.upload_reel(ep, v)
            except Exception as e:
                if "quotaExceeded" in str(e) or "uploadLimitExceeded" in str(e):
                    print(f"YouTube's daily upload limit reached; the rest go up on a later run ({e})")
                    failed = True  # show the run as failed so it's noticed
                    break
                print(f"FAILED: {e}")
                failed = True
                break  # keep episode order: don't post later ones past a failure
            state[p][ep["id"]] = {"at": now(), **res}
            save_state(state)
            note = f" ({res['privacy']})" if res.get("privacy") not in (None, a.privacy) else ""
            print(f"ok {res.get('url') or res['id']}{note}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
