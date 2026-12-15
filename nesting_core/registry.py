"""Which engines each strategy supports, and how the CLI turns (engine, strategy, options) into a config.

Engines:
    nfp      our NFP engine (Layout engine="nfp"), default of every Layout
    blf      our bottom-left-fill engine (Layout engine="blf")
    sparrow  strip packing by sparrow (`spyrrow` package); our NFP engine may still fill holes
    auto     meta strategies: the engine comes from the member configs (best_of, portfolio, split)

A strategy that takes an `engine` option gets it passed through; a strategy with one fixed engine
accepts only that engine and gets no extra option, so its behaviour is the same as before.
"""

ENGINES = ("nfp", "blf", "sparrow", "auto")

# strategy -> supported engines; the first one is the default (same as the strategy's own default)
STRATEGY_ENGINES = {
    "greedy_b": ("nfp", "blf"),
    "tiling_a": ("nfp", "blf"),
    "hybrid": ("nfp", "blf"),
    "layered": ("nfp",),
    "strip": ("sparrow",),
    "par_strip": ("sparrow",),
    "chain": ("sparrow",),
    "tile": ("sparrow",),
    "rows": ("sparrow",),
    "split": ("auto",),
    "best_of": ("auto",),
    "portfolio": ("auto",),
}

# strategies whose solve() has an `engine` option
ENGINE_OPTION = {"greedy_b", "tiling_a", "hybrid"}

# strategies whose solve() has an `optimizer` option ("none", "sa", "ga", "ga_sa")
OPTIMIZER_OPTION = {"greedy_b", "tiling_a", "hybrid"}


def buildConfig(strategy, engine=None, options=None, optimizer=None, time_limit=None):
    """Config dict {"strategy", "options", "time_limit"} for solve.solveJson; ValueError on a bad combination."""
    if strategy not in STRATEGY_ENGINES:
        raise ValueError(f"unknown strategy {strategy!r}; known: {sorted(STRATEGY_ENGINES)}")
    supported = STRATEGY_ENGINES[strategy]
    engine_given = engine
    engine = engine or supported[0]
    if engine not in supported:
        raise ValueError(f"strategy {strategy!r} does not support engine {engine!r}; supported: {list(supported)}")
    options = dict(options or {})
    for key, given in (("engine", engine_given), ("optimizer", optimizer)):
        if given is not None and key in options and options[key] != given:
            raise ValueError(f"--opt {key}={options[key]} contradicts --{key} {given}; give it once")
    if "engine" in options and strategy not in ENGINE_OPTION:
        raise ValueError(f"strategy {strategy!r} has no engine option; use --engine {supported[0]}")
    if strategy in ENGINE_OPTION and engine != supported[0]:
        options["engine"] = engine  # default engine is not written, so the options stay as before
    if optimizer is not None:
        if strategy not in OPTIMIZER_OPTION:
            raise ValueError(f"strategy {strategy!r} has no optimizer; strategies with one: {sorted(OPTIMIZER_OPTION)}")
        options["optimizer"] = optimizer
    config = {"strategy": strategy, "options": options}
    if time_limit is not None:
        config["time_limit"] = time_limit
    return config
