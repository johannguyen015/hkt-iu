#!/usr/bin/env bash
# One command per machine (Linux: GCP, Codespaces, Kaggle, any VM). Installs what is missing, takes the code of the
# branch, and runs; nothing to edit. Needs internet. Safe to run again after a stop: finished tests are skipped.
#
#   bash tools/groups/start.sh <group> <mode> [shard] [out dir]
#     group  mixed | irregular | max_mixed | tangent
#     mode   queue = shared queue on git tags (tools/groups/tagqueue.py): run <group> (home) to the end of v2t3,
#                    then help the group with the most files left; needs env G25_TOKEN (push tags). group "none" =
#                    help only. env G25_LAST = last tier of the queue (default v2t3)
#            auto  = this machine does the whole group alone (plan v2): v2t0, pick winners, v2t1, ..., v2t3
#            v2t0 v2t1 v2t2 v2t3 val test = run this one tier only (sharded: several machines, each with its own shard)
#            plan v2 tiers: v2t0 = 1/5 of train, v2t1 = 1/4, v2t2 = 1/3 (disjoint), v2t3 = all train
#            t0 t1 t2 t3 = old plan v1 (t0 = 20 files, t1 = 60, t2 = 200); not used any more
#     shard  i/K (default 0/1), or i,j/K for a machine with twice the cores (takes two parts); out dir default ~/results_g25
#   env: G25_MAX_HOURS (stop starting tests after this; use 11 on Kaggle), G25_SLOTS (default cores / 2),
#        G25_REVERSE=1 (helper for a tier already running elsewhere: starts from the end), G25_HOST (label in the CSV, default hostname), G25_TIME (seconds per test, default 110)
# First run from nothing:  curl -sSfL https://raw.githubusercontent.com/tuongvii2327/hkt-iu/feat/groups-g25/tools/groups/start.sh | bash -s -- max_mixed auto
set -u
group=${1:?group: mixed | irregular | max_mixed | tangent}
mode=${2:-auto}
shard=${3:-0/1}
out=${4:-$HOME/results_g25}
REPO=${G25_REPO:-https://github.com/tuongvii2327/hkt-iu.git}
BRANCH=${G25_BRANCH:-feat/groups-g25}
DIR=${G25_DIR:-$HOME/hkt-iu}

export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh || { echo "cannot install uv (is the internet on?)"; exit 1; }
  export PATH="$HOME/.local/bin:$PATH"
fi
if [ -d "$DIR/.git" ]; then
  git -C "$DIR" fetch -q origin "$BRANCH" && git -C "$DIR" checkout -q -f "$BRANCH" && git -C "$DIR" reset -q --hard "origin/$BRANCH"
else
  git clone -q --depth 1 --branch "$BRANCH" "$REPO" "$DIR" || exit 1
fi
cd "$DIR" || exit 1
uv sync --frozen -q || exit 1

cores=$(nproc 2>/dev/null || echo 2)
slots=${G25_SLOTS:-$(( cores / 2 ))}
[ "$slots" -lt 1 ] && slots=1
extra=()
[ -n "${G25_MAX_HOURS:-}" ] && extra+=(--max-hours "$G25_MAX_HOURS")
[ -n "${G25_TIME:-}" ] && extra+=(--time "$G25_TIME")
parts=${shard%/*}
host=${G25_HOST:-$(hostname)-s${parts//,/-}}  # one label per machine and shard
extra+=(--host "$host")
[ -n "${G25_REVERSE:-}" ] && [ "$mode" != "auto" ] && [ "$mode" != "queue" ] && extra+=(--reverse)  # helper machine: from the end of the list
mkdir -p "$out"
echo "g25: group=$group mode=$mode shard=$shard slots=$slots cores=$cores out=$out commit=$(git rev-parse --short HEAD)"

if [ "$mode" = "queue" ]; then
  home=$group; [ "$home" = "none" ] && home=""
  [ -n "${G25_LAST:-}" ] && extra+=(--last "$G25_LAST")
  [ -z "${G25_TOKEN:-}${GITHUB_TOKEN:-}" ] && echo "WARNING: no G25_TOKEN: this machine cannot claim work"
  for attempt in $(seq 1 1000); do
    if [ "$attempt" -gt 1 ]; then  # restart: take the newest code of the branch first
      git fetch -q origin "$BRANCH" && git reset -q --hard "origin/$BRANCH" && uv sync --frozen -q
    fi
    uv run python -m tools.groups.tagqueue work --home "$home" --slots "$slots" --out "$out" "${extra[@]}" \
      2>&1 | tee -a "$out/start_queue.log"
    code=${PIPESTATUS[0]}
    [ "$code" -eq 0 ] && break
    [ "$code" -eq 10 ] && { echo "STOPPED BY TIME LIMIT WITH WORK LEFT: run the same command again"; exit 10; }
    echo "queue worker stopped (code $code), restart in 30 s (attempt $attempt)"; sleep 30
  done
elif [ "$mode" = "auto" ]; then
  # whole group alone; restart the runner whenever it dies (the CSVs are the state)
  for attempt in $(seq 1 1000); do
    uv run python -m tools.groups.run_group auto --group "$group" --shard "$shard" --slots "$slots" --out "$out" "${extra[@]}" \
      2>&1 | tee -a "$out/start_${group}.log"
    [ "${PIPESTATUS[0]}" -eq 0 ] && break
    echo "runner stopped, restart in 30 s (attempt $attempt)"; sleep 30
  done
else
  # one tier, one shard; exit code 10 = stopped by G25_MAX_HOURS with work left: run this command again
  uv run python -m tools.groups.run_group run --group "$group" --tier "$mode" --shard "$shard" --slots "$slots" --out "$out" \
    "${extra[@]}" 2>&1 | tee -a "$out/start_${group}_${mode}.log"
  code=${PIPESTATUS[0]}
  [ "$code" -eq 10 ] && echo "STOPPED BY TIME LIMIT WITH WORK LEFT: run the same command again"
  exit "$code"
fi
