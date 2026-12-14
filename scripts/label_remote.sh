#!/usr/bin/env bash
# One queue machine on Linux (Colab, Kaggle, any box): clone, install, build sparrow, work until time is up.
#   LABEL_TOKEN=... bash label_remote.sh <machine name> <out folder> [max hours]
# The machine name must be unique (e.g. kaggle_a_03_s2 = account a, notebook 3, session 2).
set -euo pipefail
MACHINE="$1"; OUT="$2"; HOURS="${3:-11.5}"
BRANCH="${LABEL_BRANCH:-exp/labels-1000}"
SPARROW_REF=6186a79ecc33ba74a4b559b74eb68910c830e073
WORK="${LABEL_WORK:-$HOME/labelrun}"
mkdir -p "$WORK" "$OUT"
cd "$WORK"
if [ -d repo ]; then git -C repo pull -q; else git clone -q --depth 1 -b "$BRANCH" https://github.com/tuongvii2327/back-to-name.git repo; fi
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
uv run python scripts/label_queue.py work --machine "$MACHINE" --data "$WORK/ds/train" --out "$OUT" --max-hours "$HOURS"
