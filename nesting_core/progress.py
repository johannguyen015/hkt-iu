"""Progress hook: a strategy reports each checker-valid layout it keeps, so a run stopped by the time limit
still has its best layout (nesting_core.worker saves it). Reporting never changes what a strategy does.

    from nesting_core import progress
    progress.report(layout, report)     # report = checker report of exactly this layout (or None)
"""

_hook = None


def setHook(fn):
    """fn(layout, report) is called by report(); None turns reporting off."""
    global _hook
    _hook = fn


def report(layout, check_report=None):
    if _hook is not None:
        _hook(layout, check_report)
