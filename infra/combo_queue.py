"""Shared work queue for the combination table, kept in the `results` branch (no server needed).

A unit of work is one PART of one code: "<code>-<k>" = files k, k+K, k+2K ... of the file list (K parts),
so the parts of one code can run on different machines at the same time (files of a part still run one
after another in one process).

Every runner only writes its OWN files, so pushes from many runners never conflict:
    claims/<code>-<k>/<runner>.json         {"since", "time", "done"}: this runner works on / finished the part
    combos/<code>_e<E>_s<S>/<runner>.csv    rows of the files this runner finished for that code (any part)

Rules:
- A part is finished when the union of its code's CSVs has a row for every file of the part (or a claim says done).
- A runner never holds two parts of the same code at once (they would write the same CSV).
- The owner of a code is the live claim (heartbeat newer than LEASE_S) with the oldest `since`.
  A runner writes its claim, pushes, pulls and keeps the code only if it is the owner; otherwise it
  deletes its claim and tries the next code. Two runners asking at the same time: one wins.
- A runner refreshes `time` on every push. A runner that sleeps, is closed or loses its session stops
  refreshing; after LEASE_S its code is free and the next runner continues from the first file that
  has no row yet (in any runner's CSV).
"""

import csv
import json
import random
import shutil
import time
from pathlib import Path

import sync_results

from nesting_core.combo import pathName

LEASE_S = 45 * 60
PULL_EVERY_S = 60
CONFIRM_WAIT_S = (4.0, 12.0)  # random wait before re-checking a fresh claim


class ComboQueue:
    def __init__(self, repo_dir, runner, codes, files, dir_name, staging, parts=1):
        """codes: every code, in the order to hand out; files: names every code must run; dir_name(code);
        parts: files of a code are split in this many parts (units "<code>-<k>");
        staging: folder OUTSIDE the git clone where bench writes this runner's rows (copied in at each push,
        so git never sees a file that is being written)."""
        self.repo = Path(repo_dir)
        self.staging = Path(staging)
        self.runner = runner
        self.parts = max(int(parts), 1)
        self.codes = [f"{c}-{k}" for k in range(self.parts) for c in codes]  # units, part 0 of every code first
        self.files = list(files)
        self.dir_name = dir_name
        self.mine = {}  # code -> since
        self._pulled = 0.0
        # a new session of the same runner (fresh staging folder): start from its rows already pushed
        for path in (self.repo / "combos").glob(f"*/{runner}.csv"):
            local = self.staging / "combos" / path.parent.name / path.name
            if not local.exists():
                local.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, local)

    # ---------- paths and reads ----------

    @staticmethod
    def codeOf(unit):
        return unit.split("-")[0]

    def filesOf(self, unit):
        k = int(unit.split("-")[1])
        return self.files[k :: self.parts]

    def codeDir(self, unit):
        return self.repo / "combos" / self.dir_name(self.codeOf(unit))

    def myCsv(self, unit):
        return self.staging / "combos" / self.dir_name(self.codeOf(unit)) / f"{self.runner}.csv"

    def claimPath(self, code, runner=None):
        return self.repo / "claims" / pathName(code) / f"{runner or self.runner}.json"

    def doneFiles(self, code):
        done = set()
        paths = list(self.codeDir(code).glob("*.csv"))
        if self.myCsv(code).exists():
            paths.append(self.myCsv(code))
        for path in paths:
            with open(path, newline="", encoding="utf-8") as handle:
                done |= {row["file"] for row in csv.DictReader(handle)}
        return done

    def todoFiles(self, unit):
        done = self.doneFiles(unit)
        return [f for f in self.filesOf(unit) if f not in done]

    def claims(self, code):
        out = {}
        for path in (self.repo / "claims" / pathName(code)).glob("*.json"):
            try:
                out[path.stem] = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                continue
        return out

    def isFinished(self, code):
        if any(c.get("done") for c in self.claims(code).values()):
            return True
        return not self.todoFiles(code)

    def owner(self, code, now=None):
        """Runner holding the code now (oldest live claim), or None."""
        now = now or time.time()
        claims = self.claims(code).items()
        live = [(float(c.get("since", 0)), r) for r, c in claims if now - float(c.get("time", 0)) <= LEASE_S]
        return min(live)[1] if live else None

    # ---------- writes (own files only) ----------

    def writeClaim(self, code, done=False):
        path = self.claimPath(code)
        path.parent.mkdir(parents=True, exist_ok=True)
        since = self.mine.get(code, time.time())
        path.write_text(json.dumps({"since": since, "time": time.time(), "done": done}), encoding="utf-8")

    def dropClaim(self, code):
        self.claimPath(code).unlink(missing_ok=True)

    # ---------- queue ----------

    def pull(self, force=False):
        if force or time.time() - self._pulled > PULL_EVERY_S:
            sync_results.pullView(self.repo)
            self._pulled = time.time()

    def isFree(self, code, now):
        if code in self.mine or any(self.codeOf(u) == self.codeOf(code) for u in self.mine):
            return False
        if self.isFinished(code):
            return False
        holder = self.owner(code, now)
        return holder is None or holder == self.runner

    def claim(self, fits):
        """Claim the first free code with fits(code) True; None when nothing fits now."""
        tried = set()
        for _ in range(8):
            self.pull()
            now = time.time()
            code = next((c for c in self.codes if c not in tried and fits(c) and self.isFree(c, now)), None)
            if code is None:
                return None
            self.mine[code] = now
            self.writeClaim(code)
            sync_results.pushOwn(self.repo, self.runner, f"{self.runner}: claim {code}")
            self.pull(force=True)
            if self.owner(code) == self.runner:
                # a runner that claimed at the same moment may not have pushed yet: look once more
                time.sleep(random.uniform(*CONFIRM_WAIT_S))
                self.pull(force=True)
            if self.owner(code) == self.runner:
                return code
            del self.mine[code]  # someone claimed it first
            self.dropClaim(code)
            sync_results.pushOwn(self.repo, self.runner, f"{self.runner}: give up {code}")
            tried.add(code)
        return None

    def lost(self, code):
        """True when another runner owns a code this runner is still running (it slept past its lease)."""
        holder = self.owner(code)
        return holder is not None and holder != self.runner

    def stage(self):
        """Copy this runner's CSVs from the staging folder into the git clone (before a push)."""
        for path in (self.staging / "combos").glob(f"*/{self.runner}.csv"):
            target = self.repo / "combos" / path.parent.name / path.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)

    def heartbeat(self):
        for code in self.mine:
            self.writeClaim(code)

    def finish(self, code):
        """Code stopped here: mark done when every file has a row, else release it for others."""
        self.mine.pop(code, None)
        self.stage()
        if not self.todoFiles(code):
            self.writeClaim(code, done=True)
        else:
            self.dropClaim(code)
        # publish at once: the next pullView would otherwise bring the old claim back
        sync_results.pushOwn(self.repo, self.runner, f"{self.runner}: {'done' if not self.todoFiles(code) else 'release'} {code}")

    def remaining(self):
        return [c for c in self.codes if not self.isFinished(c)]
