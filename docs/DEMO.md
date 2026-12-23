# Oral demonstration

Run the demo from the repository root on Linux with Python, GnuCOBOL 3.2, Bubblewrap, and util-linux. The example uses archived responses from four models for the same development prompt: the base model, V2 with family sampling, and V3.3 in the planned and in random order, all trained with seed 1337. All responses used greedy decoding with a limit of 1,024 new tokens. Replaying the scores takes seconds on CPU.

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
for label, folder in (
    ("Base", "base-dev"),
    ("V2 family", "famiglie-dev"),
    ("V3.3, planned order", "v33/famiglie-v33-s1337-dev"),
    ("V3.3, random order", "v33/prova-random-s1337-dev"),
):
    completion = find(f"runs/{folder}/dev.jsonl", task)["completion"]
    result = score(task, prompt, cases, completion)
    print(f"\n{label}\n{completion[:1200]}")
    if len(completion) > 1200:
        print("[display excerpt]")
    print(f"Compiled: {result['compiled']} | Passed: {result['passed']}")
    for case in cases:
        state = next((r["state"] for r in result["cases"] if r["case_id"] == case["case_id"]), "not run")
        print(case["inputs"], "expected", case["expected"], state)
PY
```

The task asks for the average of two numbers. Every model fails both cases, in three different ways:

- **Base:** repeats fragments and cannot be assembled.
- **V2 family:** compiles and uses the requested procedure signature, `GOBACK`, and `END PROGRAM`, but computes `L-A * L-B`. For inputs 3 and 8, that expression produces 24 and the test expects 5.5.
- **V3.3, planned order:** compiles, but declares seven variables and writes two nested loops that make no sense. It returns 10 for the first case, and the second case ends with an error.
- **V3.3, random order:** starts directly again, like V2, and makes the same mistake, `L-A * L-B`.

The last two answers show what the order of the exercises changed: the form of the answer came back, but not the right formula.

## Connect the demo to the result

- **Question and data.** Can a 146.5M-parameter MiniPLE learn to complete new GnuCOBOL subprograms? The training and development sets use separate task families. The 50 final prompts were frozen before training. [Data audit](DATA.md)
- **Method.** Start with the same pretrained checkpoint and compare the base model to two full-weight SFT runs with matched input-token budgets. Choose each checkpoint by development loss. [Proposal](../PROPOSAL.md)
- **V2 result.** On the 50 final prompts, the base, family, and row models compiled 0, 32, and 27 programs respectively. Each model scored 0/50 on Pass@1. A single family accounts for 26 of the main model's 32 development passes. [Results](REPORT.md#results-frozen-final-test)
- **Follow-up result.** We trained on 3,500 more varied exercises (V3.3) and ran a new frozen test of 100 tasks once. The base, V2 family, V2 row, V3.3 in the planned order and V3.3 in random order compiled 0, 73, 25, 32 and 29 programs. Each model scored 0/100 on Pass@1. [Follow-up](REPORT.md#follow-up-training-v33)

If demonstrating live generation, verify the [selected checkpoint hash](CHECKPOINTS.md) and run the [development inference command](CHECKPOINTS.md#loading-and-inference). GPU decoding can vary across environments. The score replay above uses the exact archived responses.

## Dataset slide

**Where the data came from.** Alessandro’s earlier Qwen-COBOL project gave us 4,804 synthetic exercises and tools for checking them. For MiniPLE we audited the references, grouped related variants before splitting, and built a separate final test. Both training runs started from the course MiniPLE weights. [Project contributions and sources](REPORT.md#project-contributions-and-sources)

**What the model saw.** V2 training used 1,567 exercises from 594 families across 52 domain labels. Strings and lists were the largest groups by exercise count. One pass contained about 825k input positions, of which 350k contributed to the training loss.

**How we tested transfer.** We selected checkpoints on 260 development exercises from separate families. The final evaluation used 50 independently prepared prompts and 529 hidden input/output cases. A program had to pass every case for its exercise to count as correct. [Composition table and sources](REPORT.md#corpus-sources-and-composition)

**What we added in the follow-up.** V3.3 has 3,500 exercises from 1,274 families, each read once. The new final test has 100 tasks and 1,200 hidden cases, frozen before training. Claude wrote its tasks, and a separate Claude review checked them. [Final test V3](FINAL_TEST_V3.md)

## Verify both shared checkpoints on CPU

With the two team files under `artifacts/checkpoints/`, run this short inference check from the repository root in the project Python environment. Each command loads one checkpoint and generates up to 16 tokens on the first development prompt, `ACRONYM`. On 8 December both models produced a completion beginning with the working-storage declaration `01 WS-I   PIC 9(4).`. The full-length recorded evaluation uses the decoding settings above.

```bash
(
  set -e
  mkdir -p replications
  dest=$(mktemp -d replications/checkpoint-test.XXXXXX)
  for model in famiglie-step-144 righe-step-98; do
    OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 python3 scripts/genera_cobol.py \
      --device cpu --checkpoint "artifacts/checkpoints/$model.pt" \
      --split dev --limit 1 --max-new-tokens 16 --out "$dest/$model.jsonl"
  done
  echo "Saved both responses in $dest"
)
```
