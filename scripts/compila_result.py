"""Fill the course result.json template from the run outputs.

    python scripts/compila_result.py --out docs/risultati

Covers the two V2 arms and the two V3.3 models that ran on final test V3.
Reads the config.json, result.json and metrics.jsonl of each run, its final-test
and retention files, and the frozen data manifests. Fields that the course
defines only for pretraining tracks (A to D) are kept and marked as not
applicable, so the schema stays unchanged.
"""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
TEMPLATE = ROOT / "miniple-challenge/templates/result.json"
INHERITED_TOKENS = 49_999_872_000
TRAINING_GPU_HOURS = {"famiglie": 0.08, "righe": 0.11}
ALL_ATTEMPTS = (
    "About 5 A10G GPU-hours for the whole project, including the CE curve, failed "
    "and superseded runs. Training used about 0.40 h. The estimated total cost "
    "was $7.35. Per-run figures in docs/RUN_LOG.md and the PROPOSAL.md ledger."
)
ARMS = {
    "famiglie": "Main SFT arm: uniform family sampling, then a uniform row within the family.",
    "righe": "Ablation arm: uniform row sampling over the training set.",
}
V33_TRAINING_GPU_HOURS = {"famiglie-v33-s1337": 0.09, "prova-random-s1337": 0.09}
V33_ALL_ATTEMPTS = (
    "About 10.5 A10G GPU-hours for the whole V3.3 follow-up, including the controlled "
    "tests, final test V3, Pass@k, seen exercises and runs lost to interruptions. The cost was about $20, "
    "including CPU checks. Per-run figures in docs/RUN_LOG_V33.md and PROPOSAL.md."
)
V33_ARMS = {
    "famiglie-v33-s1337": "First V3.3 recipe: every exercise once, one per family in each round.",
    "prova-random-s1337": "V3.3 in random order (test C): every exercise once, in a seeded shuffle.",
}
# Names of the answers and scores of each run in runs/v33/finale-v3/.
V33_FINAL = {"famiglie-v33-s1337": "famiglie-v33", "prova-random-s1337": "random-v33"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fill(arm, runs=RUNS, final_name=None, final_folder="finale"):
    result = load(TEMPLATE)
    config = load(runs / arm / "config.json")
    best = load(runs / arm / "result.json")["best"]
    metrics = [json.loads(line) for line in (runs / arm / "metrics.jsonl").open()]
    checks = [m for m in metrics if "dev_ce" in m]
    final = load(runs / final_folder / f"{final_name or arm}.json")
    ce = load(runs / "finale" / f"{arm}-ce.json")
    peak = max(m.get("peak_allocated_bytes", 0) for m in metrics)
    result.update(
        status="filled",
        track="E",
        run_name=arm,
        hypothesis=(
            "Full-weight SFT of the MiniPLE 50B checkpoint on verified GnuCOBOL "
            "instruction-completion pairs improves Pass@1 on 50 unseen subprogram "
            "tasks over the unmodified base model. " + ARMS.get(arm, "")
        ),
        code_revision_or_patch=f"{config['git']} (dirty: {config['dirty']}; see docs/RUN_LOG.md)",
        command="python " + " ".join(["scripts/train_sft.py", *config["script_args"]]),
        seed=config["seed"],
        starting_condition="Official MiniPLE 50B checkpoint baselines/50b/final_l3_mix.pt, fresh AdamW and schedule",
        base_checkpoint_sha256=config["base_sha256"],
        inherited_training_tokens=INHERITED_TOKENS,
    )
    result["parameters"].update(
        unique_total_during_training=config["parameters"],
        trainable=config["parameters"],
        active_per_token=108_748_432,
        auxiliary=0,
        deployed=config["parameters"],
    )
    result["data"].update(
        manifest="dati/preparazione/v2/SHA256SUMS (training), dati/preparazione/sviluppo-v2.1/SHA256SUMS (development)",
        tokenizer_sha256=ce["tokenizer_sha256"],
        validation_sha256=ce["validation_sha256"],
        sources_and_revisions=[
            "Claude-authored GnuCOBOL tasks (dati/qwen-cobol, source JSONL sha256 3b493c51...), audited and collapsed to training v2: 1,567 examples, 594 families",
            f"train.jsonl sha256 {config['data']['train.jsonl']}",
            f"development v2.1 dev.jsonl sha256 {config['data']['dev.jsonl']}",
        ],
        mixture_by_token_count="100% COBOL SFT data",
        nonpadding_token_exposures=config["inputs"],
        replayed_tokens=f"{config['examples']} sequences, {config['distinct_examples']} distinct examples: repeats are counted in the exposures",
        auxiliary_prediction_events=0,
        sft_unmasked_response_tokens=config["targets"],
    )
    result["training"].update(
        effective_batch_tokens=f"Variable: up to {config['accumulation']} unpadded sequences per update, about {config['inputs'] // max(m['step'] for m in metrics):,} input positions on average",
        context_length=2048,
        optimizer_and_schedule="AdamW lr 5e-5, weight decay 0.01 on all parameters, clip 1.0, 5% linear warmup, cosine to 5e-6",
        precision=config["precision"],
        eval_grid_tokens=f"Not the A-D grid: development CE at step 0 and at the first update reaching 25, 50, 75, 100% of {config['budget']:,} input positions",
        all_attempts_gpu_hours=ALL_ATTEMPTS + f" This arm's training: {TRAINING_GPU_HOURS.get(arm)} h.",
    )
    result["evaluation"].update(
        final_ce=ce["loss"],
        target_ce="Not applicable to Track E (pretraining target of A-C). Kept from the template.",
        target_reached=None,
        preceding_evaluation=None,
        qualifying_evaluation=None,
        actual_evaluation_token_positions=[m["inputs"] for m in checks],
        checkpoint_sha256=best["sha256"],
        benchmark_outputs=[f"runs/finale/{arm}-benchmark.json", f"runs/finale/{arm}-ce.json", "runs/finale/base-benchmark.json", "runs/finale/base-ce.json"],
        task_specific_outputs=[
            f"runs/finale/{arm}.jsonl", f"runs/finale/{arm}.json",
            f"Final test: Pass@1 {final['passed']}/50, compiled {final['compiled']}/50, prompts with all checks {final['prompts_all_checks']}/50, instruction checks {final['checks_passed']}/200",
            f"Selected checkpoint {best['checkpoint']}: development CE {best['dev_ce']:.4f} after {best['inputs']:,} input positions",
        ],
        test_set_status="Frozen final test v2 (50 tasks, 529 hidden cases), unchanged since 2026-12-01, run once on 2026-12-08 after checkpoint selection on development CE",
    )
    result["timing"].update(
        definition="Not a Track C timing claim. Trainer elapsed time from result.json, including validations and checkpoint writes",
        process_to_target_seconds=None,
        training_start_to_target_seconds=None,
        compile_cache_policy="No torch.compile in SFT training",
        segments_and_interruptions=["One uninterrupted run"],
        preprocessing_seconds=None,
        peak_allocated_gib=round(peak / 2**30, 3),
        peak_reserved_gib=None,
    )
    result["environment"].update(
        gpu_model_and_uuid=f"{config['gpu']} on Modal (A10G, 24 GB) as the RTX 3090 stand-in; UUID not recorded",
        gpu_power_clock_policy="Modal default, not controlled",
        driver_cuda_pytorch=f"driver 620.70.06, PyTorch {config['torch']}",
        package_versions_file=f"runs/{arm}-ambiente.txt on the Modal volume",
        cpu_ram_storage="Modal container: 4 CPU, 16 GiB RAM, volume miniple-cobol",
        compile_and_thread_settings=f"{config['attention']} attention, {config['loss_backend']} loss, microbatch 1",
    )
    result["correctness_checks"] = [
        "tests/test_progetto.py: masked loss and gradients match a padded reference batch; message boundaries; checkpoint reload after one update",
        "Scorer accepts all 260 development references (920 cases) and all 50 final references (529 cases), and rejects wrong results and signatures",
        "One FP32 update from the real 50B checkpoint on CPU; development CE matches after reload",
        "Course loss and benchmarks of the base checkpoint reproduce the published 50B values",
    ]
    result["limitations"] = [
        "Final comparison uses one seed per arm; the ablation has one seed: preliminary",
        "No model solves any final task (0/50), so the Pass@1 hypothesis is not supported",
        "Development Pass@1 is dominated by one family of near-identical tasks (F-DEC-ADD-001)",
        "Base control is zero-shot; a few-shot control was checked on 20 development prompts only",
        "Runs used a Modal A10G, not an RTX 3090; greedy BF16 generation is not bit-reproducible across containers",
        "Training data is synthetic, written by Claude",
    ]
    return result


def fill_v33(arm):
    result = fill(arm, RUNS / "v33", V33_FINAL[arm], "finale-v3")
    config = load(RUNS / "v33" / arm / "config.json")
    best = load(RUNS / "v33" / arm / "result.json")["best"]
    final = load(RUNS / "v33/finale-v3" / f"{V33_FINAL[arm]}.json")
    steps = final["metrics"]["steps"]
    result.update(
        hypothesis=(
            "Full-weight SFT of the MiniPLE 50B checkpoint on the larger and more varied "
            "V3.3 training set improves Pass@1 on 100 new subprogram tasks over V2 "
            "family sampling. " + V33_ARMS[arm]
        ),
        code_revision_or_patch=(
            f"{config['git']} (dirty: {config['dirty']}, because the launcher does not upload "
            "replications/; see docs/RUN_LOG_V33.md)"
        ),
    )
    result["data"].update(
        manifest="dati/preparazione/v3.3/SHA256SUMS (training), dati/preparazione/sviluppo-v2.1/SHA256SUMS (development)",
        sources_and_revisions=[
            "Claude-authored GnuCOBOL tasks, training V3.3: 3,500 examples, 1,274 families (docs/DATA.md)",
            f"train.jsonl sha256 {config['data']['train.jsonl']}",
            f"development v2.1 dev.jsonl sha256 {config['data']['dev.jsonl']}",
        ],
        replayed_tokens=f"None: {config['examples']} sequences, {config['distinct_examples']} distinct examples, each read once",
    )
    result["training"]["all_attempts_gpu_hours"] = (
        V33_ALL_ATTEMPTS + f" This run's training: {V33_TRAINING_GPU_HOURS[arm]} h."
    )
    result["evaluation"].update(
        benchmark_outputs=[
            f"runs/v33/finale/{arm}-benchmark.json", f"runs/v33/finale/{arm}-ce.json",
            "runs/finale/base-benchmark.json", "runs/finale/base-ce.json",
        ],
        task_specific_outputs=[
            f"runs/v33/finale-v3/{V33_FINAL[arm]}.jsonl", f"runs/v33/finale-v3/{V33_FINAL[arm]}.json",
            f"runs/v33/{arm}-dev/dev.jsonl", f"runs/v33/{arm}-dev/dev-v22.json",
            f"Final test V3: Pass@1 {final['passed']}/{final['total']}, compiled {final['compiled']}/{final['total']}, prompts with all checks {final['prompts_all_checks']}/{final['total']}, instruction checks {final['checks_passed']}/{final['checks_total']}, beats the best program without logic {steps['beats_trivial']}/{final['total']}",
            f"Selected checkpoint {best['checkpoint']}: development CE {best['dev_ce']:.4f} after {best['inputs']:,} input positions",
        ],
        test_set_status=(
            "Frozen final test V3 (100 tasks, 1,200 hidden cases), frozen on 2026-12-22 before V3.3 "
            "training, run once on 2026-12-23 after checkpoint selection on development CE"
            + (". This model was added to the planned four after the development results and before any model ran on the test" if arm == "prova-random-s1337" else "")
        ),
    )
    result["environment"].update(
        driver_cuda_pytorch=f"driver 620.70.10, PyTorch {config['torch']}",
        package_versions_file=f"runs/{arm}-ambiente.txt on the Modal volume",
    )
    result["correctness_checks"] = [
        "tests/test_progetto.py: masked loss and gradients match a padded reference batch; message boundaries; checkpoint reload after one update",
        "Scorer accepts all 260 development references (2,883 cases of v2.2) and all 100 final references (1,200 cases)",
        "A second review recalculated token counts, order, learning rate and checkpoint choice of this run, and scored its answers again with separate code",
        "Course loss and benchmarks of the base checkpoint reproduce the published 50B values",
    ]
    result["limitations"] = [
        "Final comparison uses one seed per recipe: preliminary",
        "No model solves any task of final test V3 (0/100), so the hypothesis is not supported",
        "Data, order and amount of training all differ from V2, so the comparison is between whole recipes",
        "Development Pass@1 is dominated by one family of near-identical tasks (F-DEC-ADD-001)",
        "Claude wrote the training tasks and the final test; no person or independent reviewer checked every task",
        "Runs used a Modal A10G, not an RTX 3090; greedy BF16 generation is not bit-reproducible across containers",
    ]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "docs/risultati")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    results = {arm: fill(arm) for arm in ARMS} | {arm: fill_v33(arm) for arm in V33_ARMS}
    for arm, result in results.items():
        path = args.out / f"result-{arm}.json"
        text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
