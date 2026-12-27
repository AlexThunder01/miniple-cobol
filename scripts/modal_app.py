"""Run the MiniPLE COBOL pipeline on Modal.

Training and generation use the approved Modal A10G (24 GB, Ampere).
Scoring runs on CPU containers.

The repository is copied into the image as it is on disk, including `.git`, so
the trainer and generator record the real revision. The 50B checkpoint and all
run outputs live on the `miniple-cobol` volume by default. Set
`MINIPLE_MODAL_VOLUME` locally to use a fresh volume for a reproduction:

    /vol/weights/50b/final_l3_mix.pt   official checkpoint, verified by SHA-256
    /vol/runs/<name>/                   one folder per run (same layout as runs/)

Examples, from the repository root:

    modal run scripts/modal_app.py::check_env
    modal run scripts/modal_app.py::fetch_weights
    modal run scripts/modal_app.py::pilot --steps 20 --name pilot
    modal run scripts/modal_app.py::dev_eval --checkpoint runs/pilot --name pilot --limit 20
    modal run scripts/modal_app.py::retention --names base,famiglie,righe
    modal run scripts/modal_app.py::ce_curve --names famiglie,righe
    modal run scripts/modal_app.py::rescore --names finale/famiglie,famiglie-dev/dev --out replications/rescore
    modal run scripts/modal_app.py::rescore --names famiglie-dev/dev --split dev-v2.2 --out replications/rescore-v2.2
    modal run scripts/modal_app.py::check_final_test --out replications/test-v3/evidence.json
    modal run scripts/modal_app.py::check_dev_cases --out replications/dev-v2.2/evidence.json
    modal run --detach scripts/modal_app.py::pass_k --checkpoint runs/famiglie --name famiglie
    modal volume get miniple-cobol runs/pilot replications/pilot
"""

import os
import shlex
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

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

VOLUME_NAME = os.environ.get("MINIPLE_MODAL_VOLUME", "miniple-cobol")
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)

base_image = (
    modal.Image.from_registry("python:3.12-slim-trixie")
    .env({"MINIPLE_MODAL_VOLUME": VOLUME_NAME})
    .apt_install("git", "bubblewrap", "util-linux", "gnucobol")
    .pip_install("torch==2.8.0", index_url="https://download.pytorch.org/whl/cu128")
    .pip_install(
        "numpy>=1.26",
        # Version of the published runs. Release 1.0.0 dropped token_to_id.
        "tokenizers==0.23.3",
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
        ignore=[
            ".venv", ".env", ".env.*", "artifacts", "replications",
            "**/__pycache__", "**/*.pt", "**/*.ckpt", "**/*.safetensors",
            "Piano operativo MiniPLE COBOL.docx", "MiniPLE_Challenge.pdf",
            "Vast Quickstart.pdf", "vast_quickstart_updated.pdf",
        ],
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


def volume_path(path):
    """Resolve the launcher's legacy runs/ paths on the mounted volume."""
    path = Path(path)
    if path.is_relative_to(Path(REPO) / "runs"):
        return Path(VOL) / path.relative_to(REPO)
    if path.is_relative_to("runs"):
        return Path(VOL) / path
    return path


@app.function(cpu=2, memory=4096, timeout=600)
def check_env():
    sh("python --version && cobc -V && bwrap --version && git rev-parse HEAD")
    sh("git status --short")
    sh("python scripts/verifica_progetto.py")
    # Keep unittest's exit code so a failed preflight fails the Modal invocation.
    sh("python -m unittest discover -s tests -v")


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
def train(
    arm: str = "famiglie",
    name: str = "pilot",
    steps: int = 0,
    seed: int = 1337,
    dataset: str = "v2",
    one_pass: bool = False,
    order: str = "",
):
    if dataset not in {"v2", "v3", "v3.1", "v3.1.1", "v3.2", "v3.2.1", "v3.3"}:
        raise ValueError(f"Unknown training export: {dataset}")
    if one_pass and steps != 0:
        raise ValueError("--one-pass requires --steps 0")
    if order and (one_pass or steps):
        raise ValueError("--order requires --steps 0 and no --one-pass")
    started = time.monotonic()
    link_weights()
    out = volume_path(Path("runs") / name)
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sh("nvidia-smi --query-gpu=name,memory.total,memory.used,driver_version --format=csv")
    environment = out.with_name(f"{out.name}-ambiente.txt")
    sh(f"pip freeze > {shlex.quote(str(environment))}")
    command = (
        f"python scripts/train_sft.py --device cuda "
        f"--arm {shlex.quote(arm)} --out {shlex.quote(str(out))}"
    )
    if dataset != "v2":
        command += f" --train-dir dati/preparazione/{dataset}"
    if one_pass:
        command += " --one-pass"
    elif order:
        command += f" --order {shlex.quote(order)}"
    elif steps:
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
    target = volume_path(out)
    if target.exists():
        raise FileExistsError(target)
    # Modal can stop a GPU container and restart the call. Answers reach the
    # volume only when all of them are written, so a restart begins again.
    local = Path(tempfile.mkdtemp()) / target.name
    command = shlex.join([
        "python", "scripts/genera_cobol.py", "--device", "cuda",
        "--checkpoint", str(volume_path(checkpoint)), "--split", split,
        "--out", str(local),
    ])
    if limit:
        command += f" --limit {limit}"
    if few_shot:
        command += f" --few-shot {few_shot} --few-shot-format {shlex.quote(few_shot_format)}"
    try:
        sh(command)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(local, target)
    finally:
        volume.commit()
        gpu_report(started, "generate")


@app.function(volumes={VOL: volume}, cpu=8, memory=8192, timeout=4 * 3600)
def score(generations: str, out: str, split: str = "dev"):
    volume.reload()
    sh(shlex.join([
        "python", "scripts/valuta_cobol.py", "--split", split,
        "--generazioni", str(volume_path(generations)), "--out", str(volume_path(out)),
    ]))
    volume.commit()


@app.function(cpu=2, memory=2048, timeout=3600)
def score_saved(generations: str, split: str):
    # Reads the committed answers from the image, so it needs no volume or GPU.
    # Modal can reuse a container, so each job writes to its own folder.
    started = time.monotonic()
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "score.json"
        sh(shlex.join([
            "python", "scripts/valuta_cobol.py", "--split", split,
            "--generazioni", generations, "--out", str(out),
        ]))
        print(f"[{generations}] container wall time {time.monotonic() - started:.0f} s", flush=True)
        return out.read_text()


@app.function(image=eval_image, gpu="A10G", volumes={VOL: volume}, cpu=4, memory=16384, timeout=4 * 3600)
def benchmarks(name: str, limit: int = 0):
    # name: "base", or a training run such as "famiglie" (uses its selected checkpoint).
    import json

    started = time.monotonic()
    link_weights()
    if name == "base":
        checkpoint = LINK
    else:
        run = volume_path(Path("runs") / name)
        best = json.loads((run / "result.json").read_text())["best"]
        checkpoint = run / best["checkpoint"]
    # A limited run is a smoke test, kept apart from reported scores.
    folder = volume_path("runs/smoke" if limit else "runs/finale")
    loss = folder / f"{name}-ce.json"
    benchmark = folder / f"{name}-benchmark.json"
    for output in (loss, benchmark):
        if output.exists():
            raise FileExistsError(output)
    checkpoint_arg = shlex.quote(str(checkpoint))
    try:
        sh(f"sha256sum {checkpoint_arg}")
        sh(f"python scripts/valuta_loss.py --device cuda --checkpoint {checkpoint_arg} --out {shlex.quote(str(loss))}")
        command = (
            f"python miniple-challenge/scripts/evaluate.py --checkpoint {checkpoint_arg} "
            f"--data-dir miniple-challenge/baselines/validation --batch-size 8 --out {shlex.quote(str(benchmark))}"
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
    folder = volume_path("runs/ce-curve")
    folder.mkdir(parents=True, exist_ok=True)
    run = volume_path(Path("runs") / name)
    with (run / "metrics.jsonl").open() as file:
        names = [row["checkpoint"] for row in map(json.loads, file) if "checkpoint" in row]
    try:
        for checkpoint in names:
            out = folder / f"{name}-{checkpoint.removesuffix('.pt')}.json"
            if out.exists():
                print(f"Keeping {out.name}", flush=True)
                continue
            sh(
                f"python scripts/valuta_loss.py --device cuda --checkpoint {shlex.quote(str(run / checkpoint))} "
                f"--out {shlex.quote(str(out))}"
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
def rescore(names: str, out: str, split: str = ""):
    # names: committed answers under runs/, such as finale/base,famiglie-dev/dev.
    # split: needed only for a split other than dev and finale, such as dev-v2.2.
    names = names.split(",")
    paths = [Path(out) / f"{name}.json" for name in names]
    for path in paths:
        if path.exists():
            raise FileExistsError(path)
    jobs = [
        (f"runs/{name}.jsonl", split or ("finale" if name.startswith("finale/") else "dev"))
        for name in names
    ]
    for path, report in zip(paths, score_saved.starmap(jobs)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(report, encoding="utf-8", newline="\n")
        print(path)


@app.function(cpu=1, memory=2048, timeout=1200, retries=1)
def check_dev_part(shard: int, shards: int):
    import json
    import sys

    sys.path.insert(0, f"{REPO}/dati/preparazione")
    import amplia_sviluppo

    started = time.monotonic()
    report = amplia_sviluppo.run_part(shard, shards)
    print(f"[part {shard}] {time.monotonic() - started:.0f} s", flush=True)
    return json.dumps(report)


@app.local_entrypoint()
def check_dev_cases(out: str, shards: int = 90):
    import json

    path = Path(out)
    if path.exists():
        raise FileExistsError(path)
    jobs = [(shard, shards) for shard in range(shards)]
    evidence, *parts = map(json.loads, check_dev_part.starmap(jobs))
    for part in parts:
        if part["cases_sha256"] != evidence["cases_sha256"]:
            raise ValueError("The parts checked different cases")
        evidence["outcomes"] += part["outcomes"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evidence), encoding="utf-8", newline="\n")
    print(path)


@app.function(cpu=1, memory=2048, timeout=1200, retries=1)
def check_final_part(shard: int, shards: int):
    # Shard -1 compares the tasks with all known data. The others run COBOL.
    import json
    import sys

    sys.path.insert(0, f"{REPO}/dati/test-finale")
    import verifica_v3

    started = time.monotonic()
    report = verifica_v3.compare_all() if shard < 0 else verifica_v3.run_part(shard, shards)
    print(f"[part {shard}] {time.monotonic() - started:.0f} s", flush=True)
    return json.dumps(report)


@app.local_entrypoint()
def check_final_test(out: str, shards: int = 90):
    import json

    path = Path(out)
    if path.exists():
        raise FileExistsError(path)
    jobs = [(shard, shards) for shard in range(-1, shards)]
    evidence, *parts = map(json.loads, check_final_part.starmap(jobs))
    if any(part["tasks_sha256"] != evidence["tasks_sha256"] for part in parts):
        raise ValueError("The parts checked different tasks")
    evidence["outcomes"] = [row for part in parts for row in part["outcomes"]]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evidence, ensure_ascii=False), encoding="utf-8", newline="\n")
    print(path)


@app.function(gpu="A10G", volumes={VOL: volume}, cpu=4, memory=16384, timeout=2 * 3600)
def sample_part(checkpoint: str, folder: str, split: str, part: int, parts: int, options: str):
    started = time.monotonic()
    link_weights()
    target = volume_path(folder) / f"answers-{part}-of-{parts}.jsonl"
    if target.exists():
        raise FileExistsError(target)
    # As in generate: a restarted call begins again, and saves only full files.
    local = Path(tempfile.mkdtemp()) / target.name
    try:
        sh(shlex.join([
            "python", "scripts/campiona_cobol.py", "--checkpoint", str(volume_path(checkpoint)),
            "--split", split, "--part", str(part), "--parts", str(parts),
            "--out", str(local), *shlex.split(options),
        ]))
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(local, target)
    finally:
        volume.commit()
        gpu_report(started, f"sample {folder} {part}/{parts}")


@app.function(volumes={VOL: volume}, cpu=2, memory=2048, timeout=2 * 3600)
def score_sample(folder: str, split: str, index: int):
    # The scorer accepts one answer per task, so each answer index gets its own report.
    import json

    volume.reload()
    rows = [
        line
        for path in sorted(volume_path(folder).glob("answers-*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines(keepends=True)
        if json.loads(line)["sample"] == index
    ]
    with tempfile.TemporaryDirectory() as temporary:
        answers, out = Path(temporary) / "answers.jsonl", Path(temporary) / "score.json"
        answers.write_text("".join(rows), encoding="utf-8")
        sh(shlex.join([
            "python", "scripts/valuta_cobol.py", "--split", split,
            "--generazioni", str(answers), "--out", str(out),
        ]))
        shutil.copyfile(out, volume_path(folder) / f"score-{index:02}.json")
    volume.commit()


@app.local_entrypoint()
def pass_k(checkpoint: str, name: str, split: str = "dev", samples: int = 10, parts: int = 4, options: str = ""):
    # Sample several answers per task and score each one. See calcola_pass_k.py.
    if checkpoint == "base":
        checkpoint = LINK
    folder = f"runs/pass-k/{name}/{split}"
    options = f"--samples {samples} {options}"
    list(sample_part.starmap((checkpoint, folder, split, part, parts, options) for part in range(parts)))
    cases = "dev-v2.2" if split == "dev" else split
    list(score_sample.starmap((folder, cases, index) for index in range(samples)))


@app.function(cpu=1, memory=2048, timeout=1200)
def seen_cases_part(part: int, parts: int):
    import json
    import sys

    sys.path[:0] = [f"{REPO}/scripts", f"{REPO}/dati/preparazione"]
    import esercizi_visti

    started = time.monotonic()
    report = esercizi_visti.cases_part(part, parts)
    print(f"[part {part}] {time.monotonic() - started:.0f} s", flush=True)
    return json.dumps(report)


@app.local_entrypoint()
def seen_cases(parts: int = 10):
    # Cases for the training exercises in dati/preparazione/esercizi-visti.
    import json

    out = LOCAL / "dati/preparazione/esercizi-visti/casi.jsonl"
    if out.exists():
        raise FileExistsError(out)
    done = {}
    for report in seen_cases_part.starmap((part, parts) for part in range(parts)):
        done.update((row["task_id"], row) for row in json.loads(report))
    with (out.parent / "esercizi.jsonl").open(encoding="utf-8") as file:
        order = [json.loads(line)["task_id"] for line in file]
    text = "".join(json.dumps(done[task], ensure_ascii=False) + "\n" for task in order)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(out)


@app.function(gpu="A10G", volumes={VOL: volume}, cpu=4, memory=16384, timeout=3600)
def generate_seen(checkpoint: str, out: str):
    started = time.monotonic()
    link_weights()
    target = volume_path(out)
    if target.exists():
        raise FileExistsError(target)
    # As in generate: a restarted call begins again, and saves only full files.
    local = Path(tempfile.mkdtemp()) / target.name
    try:
        sh(shlex.join([
            "python", "scripts/esercizi_visti.py", "generate",
            "--checkpoint", str(volume_path(checkpoint)), "--out", str(local),
        ]))
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(local, target)
    finally:
        volume.commit()
        gpu_report(started, f"generate {out}")


@app.function(volumes={VOL: volume}, cpu=4, memory=4096, timeout=3600)
def score_seen(answers: str, out: str):
    volume.reload()
    sh(shlex.join([
        "python", "scripts/esercizi_visti.py", "score",
        "--generazioni", str(volume_path(answers)), "--out", str(volume_path(out)),
    ]))
    volume.commit()


@app.local_entrypoint()
def seen_eval(checkpoint: str, name: str):
    folder = f"runs/visti/{name}"
    generate_seen.remote(checkpoint=checkpoint, out=f"{folder}/answers.jsonl")
    score_seen.remote(answers=f"{folder}/answers.jsonl", out=f"{folder}/score.json")


@app.function(volumes={VOL: volume}, cpu=8, memory=8192, timeout=1800)
def task_loss_part(checkpoint: str):
    import json

    out = Path(tempfile.mkdtemp()) / "loss.json"
    started = time.monotonic()
    sh(shlex.join([
        "python", "scripts/perdita_per_esercizio.py",
        "--checkpoint", str(volume_path(checkpoint)), "--out", str(out),
    ]))
    print(f"[{checkpoint}] {time.monotonic() - started:.0f} s", flush=True)
    return json.loads(out.read_text(encoding="utf-8"))


@app.local_entrypoint()
def task_loss(checkpoints: str, out: str):
    # checkpoints: files on the volume, such as runs/famiglie/step-48.pt,runs/famiglie/step-97.pt
    import json

    names = checkpoints.split(",")
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    result = dict(zip(names, task_loss_part.map(names)))
    path.write_text(json.dumps(result), encoding="utf-8", newline="\n")
    print(path)


@app.function(volumes={VOL: volume}, cpu=8, memory=8192, timeout=1800)
def opening_part(checkpoint: str, part: int, parts: int, only_probability: bool):
    import json

    out = Path(tempfile.mkdtemp()) / "opening.json"
    command = shlex.join([
        "python", "scripts/prova_apertura.py", "--checkpoint", str(volume_path(checkpoint)),
        "--part", str(part), "--parts", str(parts), "--out", str(out),
    ])
    sh(command + (" --only-probability" if only_probability else ""))
    return json.loads(out.read_text(encoding="utf-8"))


@app.local_entrypoint()
def opening(checkpoints: str, out: str, parts: int = 9, only_probability: bool = False):
    # Diagnosis on development: write the first line of short answers for the model.
    import json

    names = checkpoints.split(",")
    calls = [(name, part, parts, only_probability) for name in names for part in range(parts)]
    result = {name: [] for name in names}
    for (name, *_), rows in zip(calls, opening_part.starmap(calls)):
        result[name] += rows
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result), encoding="utf-8", newline="\n")
    print(path)


@app.local_entrypoint()
def pilot(
    steps: int = 20,
    name: str = "pilot",
    arm: str = "famiglie",
    seed: int = 1337,
    dataset: str = "v2",
    one_pass: bool = False,
    order: str = "",
):
    if one_pass and steps != 0:
        raise ValueError("--one-pass requires --steps 0")
    train.remote(
        arm=arm, name=name, steps=steps, seed=seed, dataset=dataset, one_pass=one_pass,
        order=order,
    )


@app.local_entrypoint()
def dev_eval(checkpoint: str, name: str, limit: int = 0, few_shot: int = 0, few_shot_format: str = "plain"):
    # checkpoint: a run folder such as runs/pilot, or "base" for the official weights.
    if checkpoint == "base":
        checkpoint = LINK
    folder = f"runs/{name}-dev{limit or ''}"
    generate.remote(checkpoint=checkpoint, out=f"{folder}/dev.jsonl", split="dev", limit=limit, few_shot=few_shot, few_shot_format=few_shot_format)
    # The same answers are scored on the v2.1 cases and on the larger v2.2 set.
    list(score.starmap(
        (f"{folder}/dev.jsonl", f"{folder}/{out}", split)
        for out, split in (("dev.json", "dev"), ("dev-v22.json", "dev-v2.2"))
    ))
