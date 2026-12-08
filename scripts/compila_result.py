"""Fill the course result.json template for the two SFT arms from the run outputs.

    python scripts/compila_result.py --out docs/risultati

Reads runs/<arm>/config.json and result.json, the final-test and retention
files in runs/finale/, and the frozen data manifests. Fields that the course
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
    "About 4.9 A10G container-hours for the whole project up to the final test and "
    "retention benchmarks (training 0.40 h, generation and benchmarks about 4.5 h), "
    "about $7.25 in total. Per-run figures in docs/RUN_LOG.md and the PROPOSAL.md ledger."
)
ARMS = {
    "famiglie": "Main SFT arm: uniform family sampling, then a uniform row within the family.",
    "righe": "Ablation arm: uniform row sampling over the training set.",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fill(arm):
    result = load(TEMPLATE)
    config = load(RUNS / arm / "config.json")
    best = load(RUNS / arm / "result.json")["best"]
    metrics = [json.loads(line) for line in (RUNS / arm / "metrics.jsonl").open()]
    checks = [m for m in metrics if "dev_ce" in m]
    final = load(RUNS / "finale" / f"{arm}.json")
    ce = load(RUNS / "finale" / f"{arm}-ce.json")
    peak = max(m.get("peak_allocated_bytes", 0) for m in metrics)
    result.update(
        status="filled",
        track="E",
        run_name=arm,
        hypothesis=(
            "Full-weight SFT of the MiniPLE 50B checkpoint on verified GnuCOBOL "
            "instruction-completion pairs improves Pass@1 on 50 unseen subprogram "
            "tasks over the unmodified base model. " + ARMS[arm]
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
        all_attempts_gpu_hours=ALL_ATTEMPTS + f" This arm's training: {TRAINING_GPU_HOURS[arm]} h.",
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "docs/risultati")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for arm in ARMS:
        path = args.out / f"result-{arm}.json"
        path.write_text(json.dumps(fill(arm), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
