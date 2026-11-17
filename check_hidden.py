#!/usr/bin/env python3
"""Release re-posts of shorts YouTube never showed, once the old copy is private (or deleted).

The old record of each never-shown short is kept as "<id>#1" with "hidden": false, and publish.py won't post the
id again until that flips. This checks each old copy's privacy with the read-only sign-in and flips it.
  python3.11 check_hidden.py          # then commit and push the published_*.json files
"""
import json
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

HERE = Path(__file__).resolve().parent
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
