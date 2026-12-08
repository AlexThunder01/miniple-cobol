# Oral demonstration

Run the demo from the repository root on Linux with Python, GnuCOBOL 3.2, Bubblewrap, and util-linux. The example uses archived responses from the base model and the selected family-sampling checkpoint for the same development prompt. Both responses used greedy decoding with a limit of 1,024 new tokens. Replaying the scores takes seconds on CPU.

## Show one development exercise

```bash
python3 - <<'PY'
import json
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from valuta_cobol import score

def find(path, task):
    with Path(path).open(encoding="utf-8") as file:
        return next(row for line in file if (row := json.loads(line))["task_id"] == task)

task = "AVERAGE-TWO"
dev = "dati/preparazione/sviluppo-v2.1"
prompt = find(f"{dev}/dev.jsonl", task)["messages"][0]["content"]
cases = find(f"{dev}/casi.jsonl", task)["cases"]

print(prompt)
for label, folder in (("Base", "base-dev"), ("Family SFT", "famiglie-dev")):
    completion = find(f"runs/{folder}/dev.jsonl", task)["completion"]
    result = score(task, prompt, cases, completion)
    print(f"\n{label}\n{completion[:500]}")
    if len(completion) > 500:
        print("[display excerpt]")
    print(f"Compiled: {result['compiled']} | Passed: {result['passed']}")
    for case in cases:
        state = next((r["state"] for r in result["cases"] if r["case_id"] == case["case_id"]), "not run")
        print(case["inputs"], "expected", case["expected"], state)
PY
```

The base response repeats fragments and cannot be assembled. The fine-tuned response compiles and uses the requested procedure signature, `GOBACK`, and `END PROGRAM`. It computes `L-A * L-B`. For inputs 3 and 8, that expression produces 24 and the test expects 5.5. Both development cases fail.

## Connect the demo to the result

- **Question and data.** Can a 146.5M-parameter MiniPLE learn to complete new GnuCOBOL subprograms? The training and development sets use separate task families. The 50 final prompts were frozen before training. [Data audit](DATA.md)
- **Method.** Start with the same pretrained checkpoint and compare the base model to two full-weight SFT runs with matched input-token budgets. Choose each checkpoint by development loss. [Proposal](../PROPOSAL.md)
- **Result.** On the 50 final prompts, the base, family, and row models compiled 0, 32, and 27 programs respectively. Each model scored 0/50 on Pass@1. A single family accounts for 26 of the main model's 32 development passes. [Results](REPORT.md#results-frozen-final-test)

If demonstrating live generation, verify the [selected checkpoint hash](CHECKPOINTS.md) and run the [development inference command](CHECKPOINTS.md#loading-and-inference). GPU decoding can vary across environments. The score replay above uses the exact archived responses.
