#!/usr/bin/env python3
"""Start the posting workflows from cron-job.org, so posting doesn't depend on GitHub's cron or the Mac.

GitHub's scheduled runs are unreliable for this repo (Instagram's never fired; the rest ran hours late or
not at all). cron-job.org calls GitHub's API at each slot (and again 20 minutes later as a backup), which
starts the workflow with scheduled=true. The workflows check `--slots`, so a backup or a duplicate start
does nothing when the slot has already been filled.

One-time setup (keys stay in the git-ignored secrets/ folder; never paste them into chat):
  1. secrets/github_trigger_pat.txt: a fine-grained GitHub token, only for this repo,
     permission Repository -> Actions: Read and write (nothing else).
  2. secrets/cronjob_api_key.txt: an API key from cron-job.org (Settings -> API).
  3. python3.11 external_timer.py --setup     # creates or updates the jobs (safe to rerun)
     python3.11 external_timer.py --status    # last result and next run of each job
"""
import json
import sys
from pathlib import Path

import requests

REPO = "Paulie-Aditya/shorts-pipeline"
HERE = Path(__file__).resolve().parent
SECRETS = HERE / "secrets"
API = "https://api.cron-job.org"
TZ = "Asia/Kolkata"

# title -> (workflow, hours, minutes[, weekdays]) in IST; weekdays 0=Sun..6=Sat, all days if left out.
# Each slot is hit a minute after it starts and again 20 minutes later. Keep these in step with each workflow's slots.
JOBS = {
    "toon: Instagram reels (21)": ("publish-instagram.yml", [21], [1, 21]),
    "toon: Rules After Dark (11/13/17/18)": ("publish-horror.yml", [11, 13, 17, 18], [1, 21]),
    "toon: Rules After Dark (09:30)": ("publish-horror.yml", [9], [31, 51]),
    "toon: Rules After Dark long-form (Sat 19)": ("publish-horror-long.yml", [19], [1, 21], [6]),
    "toon: History shorts (10/17:30)": ("publish-history.yml", [10, 17], [1, 31, 51]),
    "toon: History shorts (12:30)": ("publish-history.yml", [12], [31, 51]),
    "toon: History shorts (15/20)": ("publish-history.yml", [15, 20], [1, 21]),
    "toon: History long-form (Sun 19)": ("publish-history-long.yml", [19], [1, 21], [0]),
}


def read_secret(name, what):
    p = SECRETS / name
    if not p.exists() or not p.read_text().strip():
        sys.exit(f"Put {what} in {p} first (see the top of this file).")
    return p.read_text().strip().strip('"').strip("'")


def cron_api(method, path, key, body=None):
    import time
    for wait in (0, 20, 40, 60, 90):
        time.sleep(wait)  # cron-job.org answers 429 when jobs are created too fast; wait and try again
        r = requests.request(method, API + path, timeout=30, json=body,
                             headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        if r.status_code != 429:
            break
        print(f"  (cron-job.org says slow down; trying again shortly)", flush=True)
    if r.status_code >= 400:
        sys.exit(f"cron-job.org {method} {path}: HTTP {r.status_code} {r.text[:300]}")
    return r.json() if r.text.strip() else {}


def check_pat(pat):
    h = {"Authorization": f"Bearer {pat}", "Accept": "application/vnd.github+json"}
    r = requests.get(f"https://api.github.com/repos/{REPO}/actions/workflows", headers=h, timeout=30)
    if r.status_code != 200:
        sys.exit(f"The GitHub token can't see this repo's workflows (HTTP {r.status_code}). "
                 "It needs access to shorts-pipeline with Actions: Read and write.")
    names = {Path(w["path"]).name for w in r.json().get("workflows", [])}
    missing = {j[0] for j in JOBS.values()} - names
    if missing:
        sys.exit(f"Workflows not found on GitHub: {', '.join(sorted(missing))}")


def job_body(title, wf, hours, minutes, pat, wdays=(-1,)):
    return {"job": {
        "title": title,
        "url": f"https://api.github.com/repos/{REPO}/actions/workflows/{wf}/dispatches",
        "enabled": True,
        "saveResponses": True,
        "requestMethod": 1,  # POST
        "requestTimeout": 30,
        "schedule": {"timezone": TZ, "expiresAt": 0, "hours": hours, "minutes": minutes,
                     "mdays": [-1], "months": [-1], "wdays": list(wdays)},
        "extendedData": {
            "headers": {"Authorization": f"Bearer {pat}", "Accept": "application/vnd.github+json",
                        "Content-Type": "application/json", "X-GitHub-Api-Version": "2022-11-28"},
            "body": json.dumps({"ref": "main", "inputs": {"scheduled": "true"}}),
        },
        "notification": {"onFailure": True, "onSuccess": False, "onDisable": True},
    }}


def setup():
    pat = read_secret("github_trigger_pat.txt", "the fine-grained GitHub token")
    key = read_secret("cronjob_api_key.txt", "the cron-job.org API key")
    check_pat(pat)
    existing = {j["title"]: j["jobId"] for j in cron_api("GET", "/jobs", key).get("jobs", [])}
    for title, (wf, hours, minutes, *wdays) in JOBS.items():
        body = job_body(title, wf, hours, minutes, pat, *wdays)
        if title in existing:
            cron_api("PATCH", f"/jobs/{existing[title]}", key, body)
            print(f"updated  {title}")
        else:
            jid = cron_api("PUT", "/jobs", key, body).get("jobId")
            print(f"created  {title} (job {jid})")
    for title, jid in existing.items():
        if title.startswith("toon:") and title not in JOBS:
            cron_api("DELETE", f"/jobs/{jid}", key)
            print(f"removed  {title} (no longer in JOBS)")
    print("\nDone. Times are IST. Check later with: python3.11 external_timer.py --status")


def status():
    key = read_secret("cronjob_api_key.txt", "the cron-job.org API key")
    from datetime import datetime
    fmt = lambda t: datetime.fromtimestamp(t).strftime("%d %b %H:%M") if t else "-"
    codes = {0: "unknown", 1: "OK", 2: "DNS error", 3: "couldn't connect", 4: "HTTP error", 5: "timeout",
             6: "response too big", 7: "bad URL", 8: "internal error", 9: "failed"}
    for j in cron_api("GET", "/jobs", key).get("jobs", []):
        if not j.get("title", "").startswith("toon:"):
            continue
        print(f"{j['title']:<45} {'on ' if j.get('enabled') else 'OFF'}  last {fmt(j.get('lastExecution'))} "
              f"{codes.get(j.get('lastStatus'), j.get('lastStatus'))}  next {fmt(j.get('nextExecution'))}")


if __name__ == "__main__":
    if "--setup" in sys.argv:
        setup()
    elif "--status" in sys.argv:
        status()
    else:
        print(__doc__)
