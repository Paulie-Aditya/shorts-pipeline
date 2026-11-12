#!/usr/bin/env python3
"""Start the posting workflows on GitHub when one of their slots is due.

GitHub's own cron is unreliable for this repo (Instagram's schedule never fired; others started hours
late), so a LaunchAgent on the Mac runs this every 15 minutes. It never posts anything itself: it keeps a
private clone up to date, asks publish.py which episode each workflow would post right now (`--needed`,
with the same slot, gap and per-day limits the workflow uses when scheduled), and if there is one, starts
that workflow with scheduled=true. The workflow re-checks everything, so starting it twice is harmless.
If the Mac was asleep, the next run after it wakes catches up (one post per workflow per run).

    python3.11 trigger_due.py            # check and trigger
    python3.11 trigger_due.py --dry-run  # only print what it would trigger
    python3.11 trigger_due.py --install  # install/refresh the LaunchAgent (every 15 min)
    python3.11 trigger_due.py --uninstall
"""
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO = "Paulie-Aditya/shorts-pipeline"
HOME = Path.home()
CLONE = HOME / "Library/Application Support/toon-trigger/shorts-pipeline"
LOG = HOME / "Library/Logs/toon-trigger.log"
LABEL = "com.toonfactory.trigger"
PLIST = HOME / f"Library/LaunchAgents/{LABEL}.plist"
os.environ["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:" + os.environ.get("PATH", "")

# workflow file -> publish.py arguments (besides the limits read from the workflow's env)
WORKFLOWS = {
    "publish-instagram.yml": ["--platform", "instagram"],
    "publish.yml": ["--platform", "youtube"],
    "publish-horror.yml": ["--channel", "horror"],
}


def log(msg):
    line = f"{datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(line)
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a") as f:
            f.write(line + "\n")
    except OSError:
        pass


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kw)


def sync_clone():
    if not (CLONE / ".git").exists():
        CLONE.parent.mkdir(parents=True, exist_ok=True)
        r = run(["gh", "repo", "clone", REPO, str(CLONE), "--", "--depth", "1", "-q"])
        if r.returncode:
            raise RuntimeError(f"clone failed: {r.stderr.strip()}")
    for cmd in (["git", "fetch", "-q", "--depth", "1", "origin", "main"], ["git", "reset", "-q", "--hard", "FETCH_HEAD"]):
        r = run(cmd, cwd=CLONE)
        if r.returncode:
            raise RuntimeError(f"{' '.join(cmd)}: {r.stderr.strip()}")


def scheduled_env(wf_text, name):
    """The value a workflow env var takes on scheduled runs: `X: ${{ (...scheduled) && 'v' || '' }}` or `X: "v"`."""
    m = re.search(rf"^\s+{name}:\s*\$\{{\{{.*?&&\s*'([^']*)'", wf_text, re.M)
    if m:
        return m.group(1)
    m = re.search(rf"^\s+{name}:\s*\$\{{\{{\s*inputs\.\w+\s*\|\|\s*'([^']*)'", wf_text, re.M)
    if m:
        return m.group(1)
    m = re.search(rf'^\s+{name}:\s*"([^"]*)"', wf_text, re.M)
    return m.group(1) if m else ""


def busy(wf):
    r = run(["gh", "run", "list", "-R", REPO, "-w", wf, "-L", "5", "--json", "status", "-q", ".[].status"])
    return any(s in ("queued", "in_progress", "waiting", "pending", "requested") for s in r.stdout.split())


def paused(wf_text):
    until = scheduled_env(wf_text, "PAUSE_UNTIL")
    if not until:
        return False
    try:
        return datetime.now().astimezone() < datetime.fromisoformat(until.replace("Z", "+00:00"))
    except ValueError:
        return False


def check(dry):
    sync_clone()
    py = sys.executable
    for wf, base in WORKFLOWS.items():
        text = (CLONE / ".github/workflows" / wf).read_text()
        if paused(text):
            continue
        args = list(base) + ["--needed", "--count", scheduled_env(text, "COUNT") or "1"]
        for env, flag in (("MIN_GAP", "--min-gap"), ("MAX_PER_DAY", "--max-per-day"), ("SLOTS", "--slots")):
            v = scheduled_env(text, env)
            if v:
                args += [flag, v]
        r = run([py, "publish.py", *args], cwd=CLONE)
        due = r.stdout.split()
        if r.returncode:
            log(f"{wf}: check failed: {(r.stderr or r.stdout).strip()[-300:]}")
            continue
        if not due:
            continue
        if busy(wf):
            log(f"{wf}: {' '.join(due)} due, but a run is already queued or running")
            continue
        if dry:
            log(f"{wf}: would start a run for {' '.join(due)}")
            continue
        r = run(["gh", "workflow", "run", wf, "-R", REPO, "-f", "scheduled=true"])
        log(f"{wf}: started a run for {' '.join(due)}" if r.returncode == 0 else f"{wf}: start failed: {r.stderr.strip()}")


def install():
    script = Path(__file__).resolve()
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>{LABEL}</string>
  <key>ProgramArguments</key><array><string>{sys.executable}</string><string>{script}</string></array>
  <key>StartInterval</key><integer>900</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>/dev/null</string>
  <key>StandardErrorPath</key><string>{LOG}</string>
</dict></plist>
""")
    uid = os.getuid()
    run(["launchctl", "bootout", f"gui/{uid}/{LABEL}"])
    r = run(["launchctl", "bootstrap", f"gui/{uid}", str(PLIST)])
    print(f"installed {PLIST}" if r.returncode == 0 else f"launchctl failed: {r.stderr.strip()}")
    print(f"log: {LOG}")


def uninstall():
    run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"])
    PLIST.unlink(missing_ok=True)
    print("removed")


if __name__ == "__main__":
    if "--install" in sys.argv:
        install()
    elif "--uninstall" in sys.argv:
        uninstall()
    else:
        try:
            check("--dry-run" in sys.argv)
        except Exception as e:
            log(f"error: {e}")
            sys.exit(1)
