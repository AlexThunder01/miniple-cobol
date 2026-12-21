"""Replay the three supplementary cases per new task with the project scorer."""
import argparse
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "dati/preparazione"))
import genera_v3 as g


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-prefix", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    directory = g.HERE / "v3.1.1"
    g.verify_files(directory, g.checksums(directory / "SHA256SUMS"))
    rows = {r["task_id"]: r for r in g.read(directory / "train.jsonl")
            if r["task_id"].startswith("V3-")}
    extra = {r["task_id"]: r["cases"] for r in g.read(HERE / "stress.jsonl")}
    assert rows.keys() == extra.keys() and len(rows) == 1843
    assert all(len(items) == 3 for items in extra.values())
    work = [(row, extra[t], None) for t, row in rows.items()]
    prefix = args.compiler_prefix.resolve() if args.compiler_prefix else None
    with tempfile.TemporaryDirectory() as scratch, ProcessPoolExecutor(
        args.workers, initializer=g.init_worker, initargs=(prefix, Path(scratch))
    ) as pool:
        failures = [r for r in pool.map(g.validate_batch, work) if r]
    if failures:
        raise SystemExit(json.dumps(failures, indent=2))
    print("All 5,529 supplementary checks passed.")


if __name__ == "__main__":
    main()
