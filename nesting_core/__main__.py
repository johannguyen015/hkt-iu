"""Command line: one entry for solving, benchmarks and data generation.

    uv run python -m nesting_core list
    uv run python -m nesting_core run input.json -o out.json --strategy strip --engine sparrow --opt prebuffer=true
    uv run python -m nesting_core run input.json --strategy greedy_b --engine blf --optimizer sa --time 60
    uv run python -m nesting_core solve input.json -o out.json --code NHmPrSbxT     # old interface (nesting_core.solve)
    uv run python -m nesting_core bench ...                                         # nesting_core.bench
    uv run python -m nesting_core gen --count 3000 --out data/gen --seed 0          # tools/gen_instances.py
    uv run python -m nesting_core optimize input.json --target order --optimizer sa --time 60   # GA / SA alone

--opt key=value: value is read as JSON when it parses (true, 0.4, [0, 90], {"a": 1}), else kept as text.
An engine a strategy does not support is an error and nothing runs (nesting_core.registry).
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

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
    spec = importlib.util.spec_from_file_location(f"tools.{name}", ROOT / "tools" / f"{name}.py")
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
    from .solve import solveJson

    try:
        config = buildConfig(args.strategy, args.engine, dict(args.opt), args.optimizer, args.time)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    data = json.loads(args.input.read_text(encoding="utf-8"))
    solution, report = solveJson(data, config, args.time)
    text = json.dumps(solution)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    print(f"n={report['n']} valid={report['valid']} WA={report['WA']:.2f}", file=sys.stderr)
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    passthrough = {"solve": lambda rest: __import__("nesting_core.solve", fromlist=["main"]).main(rest),
                   "bench": lambda rest: __import__("nesting_core.bench", fromlist=["main"]).main(rest),
                   "gen": lambda rest: _toolMain("gen_instances")(rest),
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
