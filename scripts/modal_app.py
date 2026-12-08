"""Run the MiniPLE COBOL pipeline on Modal.

Modal offers no RTX 3090, so training and generation use an A10G (24 GB, Ampere),
the closest 24 GB equivalent. Scoring runs on CPU containers.

The repository is copied into the image as it is on disk, including `.git`, so
the trainer and generator record the real revision. The 50B checkpoint and all
run outputs live on the `miniple-cobol` volume:

    /vol/weights/50b/final_l3_mix.pt   official checkpoint, verified by SHA-256
    /vol/runs/<name>/                   one folder per run (same layout as runs/)

Examples, from the repository root:

    modal run scripts/modal_app.py::check_env
    modal run scripts/modal_app.py::fetch_weights
    modal run scripts/modal_app.py::pilot --steps 20 --name pilot
    modal run scripts/modal_app.py::dev_eval --checkpoint runs/pilot --name pilot --limit 20
    modal run scripts/modal_app.py::retention --names base,famiglie,righe
    modal run scripts/modal_app.py::ce_curve --names famiglie,righe
    modal volume get miniple-cobol runs/pilot runs/
"""

from pathlib import Path
import shlex
import subprocess
import time

import modal

LOCAL = Path(__file__).resolve().parents[1]
REPO = "/repo"
VOL = "/vol"
WEIGHTS = f"{VOL}/weights/50b/final_l3_mix.pt"
LINK = f"{REPO}/miniple-challenge/baselines/50b/final_l3_mix.pt"
FLASH = (
    "https://github.com/Dao-AILab/flash-attention/releases/download/v2.8.3.post1/"
    "flash_attn-2.8.3.post1%2Bcu12torch2.8cxx11abiTRUE-cp312-cp312-linux_x86_64.whl"
)

volume = modal.Volume.from_name("miniple-cobol", create_if_missing=True)

base_image = (
    modal.Image.from_registry("python:3.12-slim-trixie")
    .apt_install("git", "bubblewrap", "util-linux", "gnucobol")
    .pip_install("torch==2.8.0", index_url="https://download.pytorch.org/whl/cu128")
    .pip_install(
        "numpy>=1.26",
        "tokenizers>=0.20",
        "datasets==5.0.1",
        "tqdm>=4.66",
        "huggingface_hub>=0.24",
        "matplotlib>=3.8",
        "packaging",
        "ninja",
        "psutil",
        "einops==0.8.2",
    )
    .run_commands(
        "pip install --no-deps liger-kernel==0.8.4 " + FLASH,
        "git config --global --add safe.directory '*'",
    )
)


def with_repo(base):
    return base.add_local_dir(
        LOCAL,
        REPO,
        ignore=["runs", ".venv", "artifacts", "**/__pycache__", "**/*.pt"],
    )


image = with_repo(base_image)
# The course benchmarks also need the harness pinned in requirements-eval.txt.
LM_EVAL = next(
    line
    for line in (LOCAL / "miniple-challenge/requirements-eval.txt").read_text().splitlines()
    if line.startswith("lm_eval")
) if modal.is_local() else ""
eval_image = with_repo(base_image.pip_install(LM_EVAL, "datasets==5.0.1"))

app = modal.App("miniple-cobol", image=image)


def sh(command, cwd=REPO):
    print("$", command, flush=True)
    subprocess.run(command, shell=True, check=True, cwd=cwd)


def link_weights():
    Path(LINK).parent.mkdir(parents=True, exist_ok=True)
    if not Path(LINK).exists():
        Path(LINK).symlink_to(WEIGHTS)


def run_dir(name):
    # Runs are written on the volume and reached through the usual runs/ path.
    target = Path(VOL) / "runs"
    target.mkdir(parents=True, exist_ok=True)
    runs = Path(REPO) / "runs"
    if not runs.exists():
        runs.symlink_to(target)
        # .gitignore has /runs/, which matches a directory but not a symlink, so
        # without this the trainer would record the run as dirty.
        exclude = Path(REPO) / ".git/info/exclude"
        exclude.parent.mkdir(parents=True, exist_ok=True)
        with exclude.open("a") as file:
            file.write("/runs\n")
    return runs / name


@app.function(cpu=2, memory=4096, timeout=600)
def check_env():
    sh("python --version; cobc -V | head -n 2; bwrap --version; git rev-parse HEAD")
    sh("git status --short | head -n 20")
    sh("python scripts/verifica_progetto.py")
    # The scorer tests compile and run COBOL inside the Bubblewrap sandbox.
    sh("python -m unittest discover -s tests -v 2>&1 | tail -n 25")


@app.function(volumes={VOL: volume}, cpu=2, memory=4096, timeout=1800)
def fetch_weights():
    if not Path(WEIGHTS).exists():
        sh("python scripts/download_checkpoints.py --checkpoint 50b", cwd=f"{REPO}/miniple-challenge")
        Path(WEIGHTS).parent.mkdir(parents=True, exist_ok=True)
        sh(f"cp {LINK} {WEIGHTS}")
        volume.commit()
    sh(f"sha256sum {WEIGHTS}")


def gpu_report(started, label):
    seconds = time.monotonic() - started
    print(f"[{label}] container wall time {seconds:.0f} s, about ${seconds / 3600 * 1.10:.2f} of A10G time", flush=True)


@app.function(gpu="A10G", volumes={VOL: volume}, cpu=4, memory=16384, timeout=6 * 3600)
def train(arm: str = "famiglie", name: str = "pilot", steps: int = 0, seed: int = 1337):
    started = time.monotonic()
    link_weights()
    out = run_dir(name)
    sh("nvidia-smi --query-gpu=name,memory.total,memory.used,driver_version --format=csv")
    sh(f"pip freeze > {out.parent}/{name}-ambiente.txt")
    command = f"python scripts/train_sft.py --device cuda --arm {arm} --out runs/{shlex.quote(name)}"
    if steps:
        command += f" --pilot-steps {steps}"
    if seed != 1337:
        command += f" --seed {seed}"
    try:
        sh(command)
    finally:
        volume.commit()
        gpu_report(started, "train")


@app.function(gpu="A10G", volumes={VOL: volume}, cpu=4, memory=16384, timeout=4 * 3600)
def generate(checkpoint: str, out: str, split: str = "dev", limit: int = 0, few_shot: int = 0, few_shot_format: str = "plain"):
    started = time.monotonic()
    link_weights()
    run_dir("")
    command = f"python scripts/genera_cobol.py --device cuda --checkpoint {shlex.quote(checkpoint)} --split {split} --out {shlex.quote(out)}"
    if limit:
        command += f" --limit {limit}"
    if few_shot:
        command += f" --few-shot {few_shot} --few-shot-format {few_shot_format}"
    try:
        sh(command)
    finally:
        volume.commit()
        gpu_report(started, "generate")


@app.function(volumes={VOL: volume}, cpu=8, memory=8192, timeout=4 * 3600)
def score(generations: str, out: str, split: str = "dev"):
    volume.reload()
    run_dir("")
    sh(f"python scripts/valuta_cobol.py --split {split} --generazioni {shlex.quote(generations)} --out {shlex.quote(out)}")
    volume.commit()


@app.function(image=eval_image, gpu="A10G", volumes={VOL: volume}, cpu=4, memory=16384, timeout=4 * 3600)
def benchmarks(name: str, limit: int = 0):
    # name: "base", or a training run such as "famiglie" (uses its selected checkpoint).
    import json

    started = time.monotonic()
    link_weights()
    run_dir("")
    if name == "base":
        checkpoint = LINK
    else:
        best = json.loads((Path(REPO) / "runs" / name / "result.json").read_text())["best"]
        checkpoint = f"{REPO}/runs/{name}/{best['checkpoint']}"
    # A limited run is a smoke test, kept apart from reported scores.
    folder = "runs/smoke" if limit else "runs/finale"
    try:
        sh(f"sha256sum {checkpoint}")
        sh(f"python scripts/valuta_loss.py --device cuda --checkpoint {checkpoint} --out {folder}/{name}-ce.json")
        command = (
            f"python miniple-challenge/scripts/evaluate.py --checkpoint {checkpoint} "
            f"--data-dir miniple-challenge/baselines/validation --batch-size 8 --out {folder}/{name}-benchmark.json"
        )
        if limit:
            command += f" --limit {limit}"
        sh(command)
    finally:
        volume.commit()
        gpu_report(started, f"benchmarks {name}")


@app.function(gpu="A10G", volumes={VOL: volume}, cpu=4, memory=16384, timeout=2 * 3600)
def course_ce(name: str):
    # Course validation CE for every checkpoint a training run saved, for the
    # plot of CE against SFT tokens. Existing outputs are kept, not recomputed.
    import json

    started = time.monotonic()
    link_weights()
    run_dir("")
    folder = Path(REPO) / "runs" / "ce-curve"
    folder.mkdir(parents=True, exist_ok=True)
    with (Path(REPO) / "runs" / name / "metrics.jsonl").open() as file:
        names = [row["checkpoint"] for row in map(json.loads, file) if "checkpoint" in row]
    try:
        for checkpoint in names:
            out = folder / f"{name}-{checkpoint.removesuffix('.pt')}.json"
            if out.exists():
                print(f"Keeping {out.name}", flush=True)
                continue
            sh(
                f"python scripts/valuta_loss.py --device cuda --checkpoint runs/{name}/{checkpoint} "
                f"--out runs/ce-curve/{out.name}"
            )
    finally:
        volume.commit()
        gpu_report(started, f"course CE {name}")


@app.local_entrypoint()
def ce_curve(names: str = "famiglie,righe,famiglie-s1338,famiglie-s1339"):
    list(course_ce.map(names.split(",")))


@app.local_entrypoint()
def retention(names: str = "base,famiglie,righe", limit: int = 0):
    names = names.split(",")
    list(benchmarks.map(names, kwargs={"limit": limit}))


@app.local_entrypoint()
def pilot(steps: int = 20, name: str = "pilot", arm: str = "famiglie", seed: int = 1337):
    # steps=0 runs the full budget.
    train.remote(arm=arm, name=name, steps=steps, seed=seed)


@app.local_entrypoint()
def dev_eval(checkpoint: str, name: str, limit: int = 0, few_shot: int = 0, few_shot_format: str = "plain"):
    # checkpoint: a run folder such as runs/pilot, or "base" for the official weights.
    if checkpoint == "base":
        checkpoint = LINK
    folder = f"runs/{name}-dev{limit or ''}"
    generate.remote(checkpoint=checkpoint, out=f"{folder}/dev.jsonl", split="dev", limit=limit, few_shot=few_shot, few_shot_format=few_shot_format)
    score.remote(generations=f"{folder}/dev.jsonl", out=f"{folder}/dev.json", split="dev")
