"""Command line: one entry for solving, test file generation, file subsets and the optimizers.

    uv run python -m nesting_core list
    uv run python -m nesting_core run input.json -o out.json --strategy strip --engine sparrow --opt prebuffer=true
    uv run python -m nesting_core run input.json --strategy greedy_b --engine blf --optimizer sa --time 60
    uv run python -m nesting_core solve input.json -o out.json                     # configs/final_config.json
    uv run python -m nesting_core gen --count 3000 --out data/gen --seed 0          # tools/gen/gen_instances.py
    uv run python -m nesting_core subset data/raw --sizes 20 100 --out results/subsets   # tools/subsets/pick_subsets.py
    uv run python -m nesting_core optimize input.json --target order --optimizer sa --time 60   # GA / SA alone

--opt key=value: value is read as JSON when it parses (true, 0.4, [0, 90], {"a": 1}), else kept as text.
An engine a strategy does not support, an unknown or mistyped --opt, a too small --time: an error and nothing runs.
`run` and `solve` run the solver in a child process that is killed at --time (nesting_core.supervise);
stdout gets only the answer JSON (when there is no -o), logs go to stderr.
Exit codes: 0 answer written, 2 bad command, 3 bad input.
"""

import time

T0 = time.time()  # the --time limit counts from here (before the heavy imports)

import argparse  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def parseOption(text):
    """'key=value' -> (key, value); value as JSON when possible."""
    if "=" not in text:
        raise argparse.ArgumentTypeError(f"--opt needs key=value, got {text!r}")
    key, raw = text.split("=", 1)
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        value = raw
    return key.strip(), value


def _toolMain(name):
    """main() of tools/<name>.py, loaded from its file (same as running the file directly)."""
    spec = importlib.util.spec_from_file_location("tools." + name.replace("/", "."), ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.main


def runList():
    from .registry import OPTIMIZER_OPTION, STRATEGY_ENGINES

    for name, engines in STRATEGY_ENGINES.items():
        opt = "  optimizer" if name in OPTIMIZER_OPTION else ""
        print(f"{name:10s} engines: {', '.join(engines)}{opt}")


def runSolve(args):
    from .registry import buildConfig
    from .supervise import EXIT_COMMAND, log, runCommand

    try:
        config = buildConfig(args.strategy, args.engine, dict(args.opt), args.optimizer)
    except ValueError as error:
        log(f"error: {error}")
        return EXIT_COMMAND
    return runCommand(args.input, args.output, config, args.time, T0)


def main(argv=None):
    global T0
    if argv is not None:  # called from code: the time counts from this call
        T0 = time.time()
    argv = list(sys.argv[1:] if argv is None else argv)
    passthrough = {"solve": lambda rest: __import__("nesting_core.solve", fromlist=["main"]).main(rest, T0),
                   "gen": lambda rest: _toolMain("gen/gen_instances")(rest),
                   "subset": lambda rest: _toolMain("subsets/pick_subsets")(rest),
                   "optimize": lambda rest: __import__("nesting_core.optimize.run", fromlist=["main"]).main(rest)}
    if argv and argv[0] in passthrough:  # old entry points, arguments unchanged
        return passthrough[argv[0]](argv[1:])
    parser = argparse.ArgumentParser(prog="python -m nesting_core")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="strategies and the engines each one supports")
    for name in passthrough:
        sub.add_parser(name, help=f"same arguments as before ({name})")
    run = sub.add_parser("run", help="solve one input with a chosen strategy / engine / options")
    run.add_argument("input", type=Path)
    run.add_argument("-o", "--output", type=Path, default=None)
    run.add_argument("--strategy", required=True)
    run.add_argument("--engine", default=None, help="default: the strategy's own engine")
    run.add_argument("--opt", type=parseOption, action="append", default=[], help="key=value, repeatable")
    run.add_argument("--optimizer", default=None, choices=["none", "sa", "ga", "ga_sa"])
    run.add_argument("--time", type=float, default=None)
    args = parser.parse_args(argv)
    if args.command == "list":
        return runList()
    return runSolve(args)


if __name__ == "__main__":
    sys.exit(main())
