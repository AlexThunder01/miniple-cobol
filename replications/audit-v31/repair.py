"""Reproduce the candidate from V3.1 and recheck all changed rows and tests."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "dati/preparazione"))
import genera_v3 as g

source = g.HERE / "v3.1"
out = HERE / "v3.1.1"
if out.exists():
    raise FileExistsError(out)
prefix = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
version = subprocess.check_output(
    [str(prefix / "bin/cobc") if prefix else "cobc", "-V"], text=True
).splitlines()[0]
verified = g.verified_references(source, version)
summary = json.loads((source / "riepilogo.json").read_text())
token_path = g.UPSTREAM / "baselines/validation/tokenizer.json"
assert g.sha(token_path) == g.TOKENIZER_SHA256
token = g.Tokenizer.from_file(str(token_path))
train = g.read(source / "train.jsonl")
rows = {r["task_id"]:r for r in train}
records = g.read(source / "casi.jsonl")
cases = {r["task_id"]:r["cases"] for r in records}
ledger = g.read(source / "registro.jsonl")
manual = g.read(HERE / "manual.jsonl")
index = g.overlap_index()
changed = []
with tempfile.TemporaryDirectory() as work:
    g.init_worker(prefix, Path(work))
    for item in manual:
        task = item["task_id"]
        row = rows[task]
        if item["failure"]:
            assert row["family_id"] in {"F-V3-RUN-TABLE-RUN-RANGE", "F-V3-RUN-TABLE-RUN-SUM"}
            q, a = row["messages"]
            for msg, field in [(q,"05 RESULT OCCURS 12 TIMES"), (a,"01 WS-RUN")]:
                old = field + " PIC S9(6)."
                assert msg["content"].count(old) == 1
                msg["content"] = msg["content"].replace(old, field + " PIC S9(9).")
            row["input_tokens"], row["assistant_targets"] = g.count_tokens(row, token)
            assert not list(g.overlaps(row, index))
            changed.append(task)
        cases[task].extend(item["cases"])
        assert len({json.dumps(x["inputs"],sort_keys=True) for x in cases[task]}) == len(cases[task])
        failure = g.validate_batch((row, cases[task], None))
        if failure:
            raise ValueError(failure)
for item in ledger:
    if item["state"] == "retained" and item["task_id"] in cases:
        item["new_runtime_cases"] = len(cases[item["task_id"]])
summary.update(
    passed_cases=sum(map(len,cases.values())),
    reused_references=sum(verified[k]==(rows[k],v) for k,v in cases.items()),
    input_tokens=sum(r["input_tokens"] for r in train),
    assistant_targets=sum(r["assistant_targets"] for r in train),
    max_sequence_tokens=1+max(r["input_tokens"] for r in train),
    corrected=changed,
)
for path in [Path(__file__).resolve(), HERE / "manual.jsonl", source / "SHA256SUMS"]:
    summary["inputs_sha256"][str(path.relative_to(g.ROOT))] = g.sha(path)
assert len(changed)==8 and summary["passed_cases"]==33052 and summary["reused_references"]==1819
out.mkdir()
for name, data in [("train",train),("casi",records),("registro",ledger)]:
    g.write_rows(out / (name+".jsonl"),data)
(out/"riepilogo.json").write_text(json.dumps(summary,indent=2)+"\n")
(out/"SHA256SUMS").write_text("".join(f"{g.sha(f)}  {f.name}\n" for f in sorted(out.iterdir())))
print("Rechecked",sum(len(cases[i["task_id"]]) for i in manual),"cases.")
