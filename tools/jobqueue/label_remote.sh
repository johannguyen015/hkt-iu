#!/usr/bin/env bash
# One queue machine on Linux (Colab, Kaggle, any box): clone, install, build sparrow, work until time is up.
#   LABEL_TOKEN=... bash label_remote.sh <machine name> <out folder> [max hours]
# The machine name must be unique (e.g. kaggle_a_03_s2 = account a, notebook 3, session 2).
# Repo to clone and tag: LABEL_REPO=owner/name, else the origin of the clone this script is in.
# A script downloaded on its own has no origin, so it needs LABEL_REPO.
set -euo pipefail
MACHINE="$1"; OUT="$2"; HOURS="${3:-11.5}"
BRANCH="${LABEL_BRANCH:-main}"
SPARROW_REF=6186a79ecc33ba74a4b559b74eb68910c830e073
WORK="${LABEL_WORK:-$HOME/labelrun}"
SELF="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="${LABEL_REPO:-}"
if [ -z "$REPO" ]; then
  URL="$(git -C "$SELF" remote get-url origin 2>/dev/null || git -C "$WORK/repo" remote get-url origin 2>/dev/null || true)"
  REPO="$(printf '%s' "$URL" | sed -nE 's#.*github\.com[:/]+([^/]+/[^/]+)/?$#\1#p')"
  REPO="${REPO%.git}"
fi
[ -n "$REPO" ] || { echo "set LABEL_REPO=owner/name" >&2; exit 1; }
export LABEL_REPO="$REPO"
mkdir -p "$WORK" "$OUT"
cd "$WORK"
if [ -d repo ]; then git -C repo pull -q; else git clone -q --depth 1 -b "$BRANCH" "https://github.com/$REPO.git" repo; fi
[ -d ds ] || git clone -q --depth 1 https://github.com/miqua2308/ITHackathon.git ds
command -v uv >/dev/null || { curl -LsSf https://astral.sh/uv/install.sh | sh; }
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
if [ ! -x sparrow/target/release/sparrow ]; then
  command -v cargo >/dev/null || curl -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
  [ -d sparrow ] || git clone -q https://github.com/JeroenGar/sparrow.git sparrow
  git -C sparrow checkout -q "$SPARROW_REF"
  cargo build -q --release --manifest-path sparrow/Cargo.toml -p sparrow-cli --bin sparrow
fi
export SPARROW_BIN="$WORK/sparrow/target/release/sparrow"
cd repo
uv sync -q --frozen --group tools
uv run python tools/jobqueue/label_queue.py work --machine "$MACHINE" --data "$WORK/ds/train" --out "$OUT" --max-hours "$HOURS"
