#!/usr/bin/env python3
"""Release re-posts of shorts YouTube never showed, once the old copy is private (or deleted).

The old record of each never-shown short is kept as "<id>#1" with "hidden": false, and publish.py won't post the
id again until that flips. This checks each old copy's privacy with the read-only sign-in and flips it.
  python3.11 check_hidden.py          # then commit and push the published_*.json files
  python3.11 check_hidden.py --hide history   # or horror: sign in once (browser) and set that channel's
                                              # never-shown copies to private, then check as above.
The --hide sign-in asks for permission to edit videos; it is used for this run only and never saved.
"""
import sys
import json
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

HERE = Path(__file__).resolve().parent
CHANNELS = {"history": ("published_history.json", "Wait, That Happened?"),
            "horror": ("published_horror.json", "Rules After Dark")}


def hide(channel):
    """Set the channel's never-shown old copies to private, with a one-off sign-in that isn't stored."""
    from google_auth_oauthlib.flow import InstalledAppFlow
    state_file, title = CHANNELS[channel]
    s = json.loads((HERE / state_file).read_text())
    ids = [v["id"] for k, v in s["youtube"].items() if k.endswith("#1") and not v.get("hidden")]
    if not ids:
        return print(f"{title}: nothing to hide")
    print(f"Sign in and pick the channel \"{title}\" in the browser.")
    flow = InstalledAppFlow.from_client_secrets_file(str(HERE / "secrets" / "youtube_client_secret.json"),
                                                     ["https://www.googleapis.com/auth/youtube.force-ssl"])
    yt = build("youtube", "v3", credentials=flow.run_local_server(port=0, prompt="consent"), cache_discovery=False)
    me = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
    if not me or me[0]["snippet"]["title"] != title:
        sys.exit(f"That sign-in is for \"{me[0]['snippet']['title'] if me else '?'}\", not \"{title}\". Nothing changed.")
    keep = ("privacyStatus", "embeddable", "license", "publicStatsViewable", "selfDeclaredMadeForKids",
            "containsSyntheticMedia")
    for v in yt.videos().list(part="status", id=",".join(ids)).execute().get("items", []):
        st = {k: v["status"][k] for k in keep if k in v["status"]}  # send the rest back unchanged
        st["privacyStatus"] = "private"
        yt.videos().update(part="status", body={"id": v["id"], "status": st}).execute()
        print(f"  private: {v['id']}")

if "--hide" in sys.argv:
    hide(sys.argv[sys.argv.index("--hide") + 1])
for state_file, token in [("published_history.json", "youtube_token_history.json"),
                          ("published_horror.json", "youtube_token_horror.json")]:
    path = HERE / state_file
    s = json.loads(path.read_text())
    todo = {k: v for k, v in s["youtube"].items() if k.endswith("#1") and not v.get("hidden")}
    if not todo:
        continue
    c = Credentials.from_authorized_user_file(str(HERE / "secrets" / token))
    if not c.valid:
        c.refresh(Request())
    yt = build("youtube", "v3", credentials=c, cache_discovery=False)
    ids = [v["id"] for v in todo.values()]
    found = {v["id"]: v["status"]["privacyStatus"]
             for v in yt.videos().list(part="status", id=",".join(ids)).execute().get("items", [])}
    for k, rec in todo.items():
        p = found.get(rec["id"], "deleted")
        if p in ("private", "deleted"):
            rec["hidden"] = True
        print(f"{state_file[10:-5]:8s} {k[:-2]:24s} {p:9s} {'-> will re-post' if rec.get('hidden') else 'still waiting'}")
    path.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n")
