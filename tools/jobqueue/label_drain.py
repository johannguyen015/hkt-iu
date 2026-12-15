"""Drain machines of the label queue: let each slot finish the unit it runs now, then stop it.

    uv run python tools/jobqueue/label_drain.py --kill local_00 local_01 --watch cs_main cs_main2

--kill (machines on this computer): when a slot's unit has its result, the slot process tree is killed and any
unit it already claimed after that is released (its claim tag deleted), so another machine takes it.
--watch (machines elsewhere): only reports when their current units are done (the user stops them by hand).
Exits when every slot of both lists is done. Needs LABEL_TOKEN.
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import label_queue as q  # noqa: E402

POLL_S = 30.0


def openClaims(messages):
    """[(cfg, stem, attempt, machine, slot)] of claims with no result; messages caches tag sha -> message."""
    out = subprocess.run(
        ["git", "ls-remote", "--tags", f"https://github.com/{q.repo()}.git", "refs/tags/lq/*", "refs/tags/ld/*"],
        capture_output=True,
        text=True,
        check=True,
        timeout=300,
    ).stdout
    refs, shas = [], {}
    for line in out.splitlines():
        sha, ref = line.split("\t")
        name = ref.removeprefix("refs/tags/")
        if not name.endswith("^{}"):
            refs.append(name)
            shas[name] = sha
    claims, results = q.parseRefs(refs)
    rows = []
    for name in refs:
        parts = name.split("/")
        if parts[0] != "lq" or (parts[1], parts[2]) in results:
            continue
        if int(parts[3][1:]) != claims[(parts[1], parts[2])]:
            continue
        sha = shas[name]
        if sha not in messages:
            _, tag = q._api("GET", f"/git/tags/{sha}")
            messages[sha] = tag.get("message", "")
        words = messages[sha].split()
        slot = int(words[2]) if len(words) > 2 and words[1] == "slot" and words[2].isdigit() else -1
        rows.append((parts[1], parts[2], parts[3], words[0] if words else "?", slot))
    return rows


def killSlot(machine, slot):
    """Kill the process tree of one slot of a local worker (Windows)."""
    script = (
        "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { $_.CommandLine -match "
        f"'--machine {machine} ' -and $_.CommandLine -match '--slot {slot}$' -and $_.CommandLine -match 'venv' }} | "
        "ForEach-Object { taskkill /T /F /PID $_.ProcessId | Out-Null }"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=False)


def release(cfg, stem, attempt):
    status, _ = q._api("DELETE", f"/git/refs/tags/lq/{cfg}/{stem}/{attempt}")
    print(f"released lq/{cfg}/{stem}/{attempt} ({status})", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--kill", nargs="*", default=[])
    parser.add_argument("--watch", nargs="*", default=[])
    args = parser.parse_args()
    messages = {}
    first = {}  # (machine, slot) -> unit it ran when we started
    for cfg, stem, _, machine, slot in openClaims(messages):
        if machine in args.kill + args.watch:
            first[(machine, slot)] = (cfg, stem)
    for key, unit in sorted(first.items()):
        print(f"{key[0]} slot {key[1]}: waiting for {unit[0]}/{unit[1]}", flush=True)
    left = dict(first)
    while left:
        time.sleep(POLL_S)
        rows = openClaims(messages)
        running = {(m, s): (c, st, a) for c, st, a, m, s in rows}
        for key, unit in list(left.items()):
            now = running.get(key)
            if now is not None and (now[0], now[1]) == unit:
                continue  # still on its first unit
            machine, slot = key
            if machine in args.kill:
                killSlot(machine, slot)
                time.sleep(5)
                for c, st, a, m, s in openClaims(messages):  # anything it claimed meanwhile goes back
                    if (m, s) == key:
                        release(c, st, a)
                print(f"STOPPED {machine} slot {slot} after {unit[0]}/{unit[1]}", flush=True)
            else:
                print(f"DONE {machine} slot {slot}: {unit[0]}/{unit[1]} finished; stop it now", flush=True)
            del left[key]
    print("all drained", flush=True)


if __name__ == "__main__":
    main()
