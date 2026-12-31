"""Build the enclosure modules, check them and write their files to build/.

    freecadcmd build_all.py                           every module
    NUFLOW_MODULES=oven,internals freecadcmd build_all.py

Set NUFLOW_MODULES to pick modules, because freecadcmd treats extra arguments
as files to open. Each module may define OVERLAP_OK, a list of name pairs that
may overlap.
"""
import importlib
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import params as P  # noqa: E402


def main():
    failed = [name for name, ok, _ in P.checks() if not ok]
    print("params: " + ("all checks pass" if not failed else f"failed {failed}"))
    everything, problems = [], []
    names = [n for n in os.environ.get("NUFLOW_MODULES", ",".join(lib.MODULES)).split(",") if n]
    for name in names:
        module = importlib.import_module(name)
        parts, bad = lib.run(name, module.build, getattr(module, "OVERLAP_OK", ()))
        everything.append((name, parts))
        problems += bad
    # Overlaps between modules. Pairs inside one module were checked above.
    allowed = [p for name in names for p in getattr(sys.modules[name], "OVERLAP_OK", ())]
    owner = {p["name"]: name for name, parts in everything for p in parts}
    if len(owner) != sum(len(parts) for _, parts in everything):
        problems.append("two modules use the same part name")
    if len(everything) > 1:
        for a, b, volume in lib.overlaps([p for _, parts in everything for p in parts], ignore=allowed):
            if owner[a] != owner[b]:
                problems.append(f"overlap {owner[a]}.{a} and {owner[b]}.{b}: {volume} mm3")
                print("  " + problems[-1])
    print(f"total: {len(problems)} problems")
    return 1 if problems or failed else 0


try:
    code = main()
except Exception:
    traceback.print_exc()
    code = 2
sys.stdout.flush()
os._exit(code)
