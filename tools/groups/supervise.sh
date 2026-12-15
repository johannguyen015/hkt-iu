#!/usr/bin/env bash
# Run one tier of one group until every unit of this shard is done; restart the runner when it dies.
# Use inside tmux on GCP / Codespaces (machines without a time limit):
#   tmux new -s g25 'bash tools/groups/supervise.sh max_mixed t1 0/1 16 results_g25'
# Args: group tier shard slots [out] [more run_group args...]. Log: <out>/supervise_<group>_<tier>.log
set -u
group=$1; tier=$2; shard=$3; slots=$4; out=${5:-results_g25}; shift 5 2>/dev/null || shift $#
mkdir -p "$out"
log="$out/supervise_${group}_${tier}.log"
for attempt in $(seq 1 1000); do
  echo "$(date -u +%FT%TZ) attempt $attempt: start" | tee -a "$log"
  uv run python -m tools.groups.run_group run --group "$group" --tier "$tier" --shard "$shard" \
    --slots "$slots" --out "$out" "$@" 2>&1 | tee -a "$log"
  code=${PIPESTATUS[0]}
  if [ "$code" -eq 0 ]; then
    echo "$(date -u +%FT%TZ) done: nothing left for $group $tier shard $shard" | tee -a "$log"
    exit 0
  fi
  echo "$(date -u +%FT%TZ) runner exit $code: restart in 30 s" | tee -a "$log"
  sleep 30
done
exit 1
