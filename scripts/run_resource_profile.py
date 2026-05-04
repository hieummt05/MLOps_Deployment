#!/usr/bin/env python3
"""
Resource profiling script for MLOps research.

For each model, this script:
  1. Spawns the training subprocess and monitors its RAM/CPU via psutil.
  2. Records peak RAM (MB), average CPU (%), and total wall-clock training time (s).
  3. After training, measures model size on disk (KB) for each task.
  4. Loads the saved model and benchmarks inference latency (ms/request) over N calls.
  5. Writes a JSON resource profile and a Markdown summary table.

This data supports the research question:
  "What is the resource consumption profile of each model tier (classical ML,
   shallow neural) within a resource-constrained MLOps pipeline?"
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import psutil
import joblib


# ---------------------------------------------------------------------------
# Model registry
# ---------------------------------------------------------------------------

MODEL_SPECS = {
    "lr": {
        "label": "TF-IDF + Logistic Regression",
        "tier": "Classical ML",
        "script": "scripts/train_baseline_lr.py",
    },
    "svm": {
        "label": "TF-IDF + LinearSVM",
        "tier": "Classical ML",
        "script": "scripts/train_baseline_svm.py",
    },
    "mlp": {
        "label": "TF-IDF + MLP",
        "tier": "Shallow Neural",
        "script": "scripts/train_baseline_mlp.py",
    },
}

TASKS = ("sentiment", "user_need")

# ---------------------------------------------------------------------------
# RAM/CPU monitor (background thread)
# ---------------------------------------------------------------------------


class ProcessMonitor:
    """Samples RSS memory and CPU of a subprocess at fixed intervals."""

    def __init__(self, pid: int, interval: float = 0.05):
        self.pid = pid
        self.interval = interval
        self._samples_ram: list[float] = []   # MB
        self._samples_cpu: list[float] = []   # %
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join()

    def _run(self) -> None:
        try:
            proc = psutil.Process(self.pid)
            # First call to cpu_percent starts the baseline measurement.
            proc.cpu_percent(interval=None)
            while not self._stop.is_set():
                try:
                    mem_mb = proc.memory_info().rss / (1024 * 1024)
                    cpu_pct = proc.cpu_percent(interval=None)
                    self._samples_ram.append(mem_mb)
                    self._samples_cpu.append(cpu_pct)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    break
                time.sleep(self.interval)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    @property
    def peak_ram_mb(self) -> float:
        return max(self._samples_ram, default=0.0)

    @property
    def avg_cpu_pct(self) -> float:
        valid = [v for v in self._samples_cpu if v > 0]
        return sum(valid) / len(valid) if valid else 0.0

    @property
    def sample_count(self) -> int:
        return len(self._samples_ram)


# ---------------------------------------------------------------------------
# Training runner with profiling
# ---------------------------------------------------------------------------


def run_training_with_profiling(
    command: list[str],
    log_path: Path,
) -> dict:
    """Run training subprocess, monitor resources, return profiling dict."""
    log_path.parent.mkdir(parents=True, exist_ok=True)

    t_start = time.perf_counter()
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    monitor = ProcessMonitor(proc.pid, interval=0.05)
    monitor.start()

    stdout_bytes, stderr_bytes = proc.communicate()
    t_end = time.perf_counter()

    monitor.stop()

    wall_time_s = t_end - t_start
    log_path.write_text(
        "\n".join([
            f"Command: {' '.join(command)}",
            "",
            "STDOUT:",
            stdout_bytes.decode("utf-8", errors="replace").strip(),
            "",
            "STDERR:",
            stderr_bytes.decode("utf-8", errors="replace").strip(),
            "",
            f"Exit code: {proc.returncode}",
        ]).strip() + "\n",
        encoding="utf-8",
    )

    return {
        "exit_code": proc.returncode,
        "wall_time_s": round(wall_time_s, 3),
        "peak_ram_mb": round(monitor.peak_ram_mb, 1),
        "avg_cpu_pct": round(monitor.avg_cpu_pct, 1),
        "monitor_samples": monitor.sample_count,
    }


# ---------------------------------------------------------------------------
# Model size measurement
# ---------------------------------------------------------------------------


def measure_model_sizes(model_dir: Path, tasks: tuple[str, ...]) -> dict[str, float]:
    """Return {task: size_kb} for saved model.joblib files."""
    sizes: dict[str, float] = {}
    for task in tasks:
        model_file = model_dir / task / "model.joblib"
        if model_file.exists():
            sizes[task] = round(model_file.stat().st_size / 1024, 1)
        else:
            sizes[task] = 0.0
    return sizes


# ---------------------------------------------------------------------------
# Inference latency benchmark
# ---------------------------------------------------------------------------


def benchmark_inference(
    model_dir: Path,
    task: str,
    sample_texts: list[str],
    n_warmup: int = 5,
    n_calls: int = 100,
) -> dict:
    """Load model, run N inference calls, return latency stats (ms)."""
    model_file = model_dir / task / "model.joblib"
    if not model_file.exists() or not sample_texts:
        return {"status": "skipped"}

    pipeline = joblib.load(model_file)

    # Warmup
    for text in sample_texts[:n_warmup]:
        pipeline.predict([text])

    latencies: list[float] = []
    for i in range(n_calls):
        text = sample_texts[i % len(sample_texts)]
        t0 = time.perf_counter()
        pipeline.predict([text])
        t1 = time.perf_counter()
        latencies.append((t1 - t0) * 1000)  # ms

    latencies.sort()
    return {
        "status": "ok",
        "n_calls": n_calls,
        "mean_ms": round(sum(latencies) / len(latencies), 3),
        "p50_ms": round(latencies[int(len(latencies) * 0.50)], 3),
        "p95_ms": round(latencies[int(len(latencies) * 0.95)], 3),
        "p99_ms": round(latencies[int(len(latencies) * 0.99)], 3),
        "min_ms": round(latencies[0], 3),
        "max_ms": round(latencies[-1], 3),
    }


# ---------------------------------------------------------------------------
# Load sample texts for inference benchmarking
# ---------------------------------------------------------------------------


def load_sample_texts(input_csv: Path, text_column: str, n: int = 50) -> list[str]:
    import csv
    texts: list[str] = []
    with input_csv.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            text = row.get(text_column, "").strip()
            if text:
                texts.append(text)
            if len(texts) >= n:
                break
    return texts


# ---------------------------------------------------------------------------
# Load accuracy metrics
# ---------------------------------------------------------------------------


def load_accuracy_metrics(report_dir: Path, task: str) -> dict:
    metrics_path = report_dir / f"{task}_metrics.json"
    if not metrics_path.exists():
        return {}
    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    return {
        "accuracy": data.get("accuracy"),
        "macro_f1": data.get("macro_f1"),
        "weighted_f1": data.get("weighted_f1"),
        "train_size": data.get("train_size"),
        "test_size": data.get("test_size"),
    }


# ---------------------------------------------------------------------------
# Report writers
# ---------------------------------------------------------------------------


def write_json_profile(path: Path, profiles: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(profiles, indent=2, ensure_ascii=False), encoding="utf-8")


def write_markdown_report(path: Path, profiles: list[dict], experiment_name: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write("# Resource Profile Report\n\n")
        f.write(f"- Experiment: `{experiment_name}`\n")
        f.write(f"- Generated: `{time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}`\n\n")

        f.write("## Research context\n\n")
        f.write(
            "This report measures resource consumption (RAM, CPU, training time, model size, "
            "inference latency) across model tiers to support the research question: "
            "_What is the minimum hardware profile needed to run a functional MLOps workflow "
            "for Vietnamese text classification?_\n\n"
        )

        # --- Training resource table ---
        f.write("## Training resource consumption\n\n")
        f.write("| Model | Tier | Train Time (s) | Peak RAM (MB) | Avg CPU (%) |\n")
        f.write("|---|---|---:|---:|---:|\n")
        for p in profiles:
            training = p.get("training", {})
            if training.get("exit_code", 1) != 0:
                f.write(f"| `{p['label']}` | {p['tier']} | FAILED | - | - |\n")
            else:
                f.write(
                    f"| `{p['label']}` | {p['tier']} "
                    f"| {training.get('wall_time_s', '-')} "
                    f"| {training.get('peak_ram_mb', '-')} "
                    f"| {training.get('avg_cpu_pct', '-')} |\n"
                )
        f.write("\n")

        # --- Accuracy + model size table ---
        for task in TASKS:
            f.write(f"## Task: `{task}` — accuracy + model size\n\n")
            f.write("| Model | Tier | Accuracy | Macro-F1 | Model Size (KB) |\n")
            f.write("|---|---|---:|---:|---:|\n")
            for p in profiles:
                acc = p.get("accuracy", {}).get(task, {})
                size_kb = p.get("model_size_kb", {}).get(task, "-")
                if not acc:
                    f.write(f"| `{p['label']}` | {p['tier']} | - | - | {size_kb} |\n")
                else:
                    f.write(
                        f"| `{p['label']}` | {p['tier']} "
                        f"| {acc.get('accuracy', '-'):.4f} "
                        f"| {acc.get('macro_f1', '-'):.4f} "
                        f"| {size_kb} |\n"
                    )
            f.write("\n")

        # --- Inference latency table ---
        for task in TASKS:
            f.write(f"## Task: `{task}` — inference latency\n\n")
            f.write("| Model | Tier | Mean (ms) | P50 (ms) | P95 (ms) | P99 (ms) |\n")
            f.write("|---|---|---:|---:|---:|---:|\n")
            for p in profiles:
                lat = p.get("inference_latency", {}).get(task, {})
                if lat.get("status") != "ok":
                    f.write(f"| `{p['label']}` | {p['tier']} | - | - | - | - |\n")
                else:
                    f.write(
                        f"| `{p['label']}` | {p['tier']} "
                        f"| {lat['mean_ms']} "
                        f"| {lat['p50_ms']} "
                        f"| {lat['p95_ms']} "
                        f"| {lat['p99_ms']} |\n"
                    )
            f.write("\n")

        # --- Resource efficiency ratio ---
        f.write("## Resource efficiency analysis\n\n")
        f.write(
            "Resource Efficiency Ratio = Macro-F1 / Peak RAM (MB). "
            "Higher ratio = better accuracy per unit of memory.\n\n"
        )
        for task in TASKS:
            f.write(f"### Task: `{task}`\n\n")
            f.write("| Model | Tier | Macro-F1 | Peak RAM (MB) | Efficiency Ratio |\n")
            f.write("|---|---|---:|---:|---:|\n")
            for p in profiles:
                training = p.get("training", {})
                acc = p.get("accuracy", {}).get(task, {})
                ram = training.get("peak_ram_mb", 0)
                macro_f1 = acc.get("macro_f1") if acc else None
                if macro_f1 and ram and ram > 0:
                    ratio = round(macro_f1 / ram, 6)
                    f.write(
                        f"| `{p['label']}` | {p['tier']} "
                        f"| {macro_f1:.4f} | {ram} | {ratio} |\n"
                    )
                else:
                    f.write(f"| `{p['label']}` | {p['tier']} | - | - | - |\n")
            f.write("\n")

        # --- Raw JSON links ---
        f.write("## Raw profiles\n\n")
        for p in profiles:
            f.write(f"- `{p['label']}`: see `resource_profiles.json`\n")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        required=True,
        help="Gold dataset CSV path.",
    )
    parser.add_argument(
        "--text-column",
        default="cleaned_text",
        help="Text column name.",
    )
    parser.add_argument(
        "--models",
        default="lr,svm,mlp",
        help="Comma-separated model IDs to profile.",
    )
    parser.add_argument(
        "--experiment-name",
        default="resource_profile",
        help="Folder name under models/benchmarks and reports/benchmarks.",
    )
    parser.add_argument(
        "--python",
        default=sys.executable,
        help="Python executable.",
    )
    parser.add_argument("--min-class-count", type=int, default=2)
    parser.add_argument("--test-ratio", type=float, default=0.2)
    parser.add_argument("--max-features", type=int, default=5000)
    parser.add_argument(
        "--inference-calls",
        type=int,
        default=100,
        help="Number of single-text inference calls per model per task.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    selected_models = [m.strip() for m in args.models.split(",") if m.strip()]

    reports_root = Path("reports/benchmarks") / args.experiment_name
    models_root = Path("models/benchmarks") / args.experiment_name
    reports_root.mkdir(parents=True, exist_ok=True)
    models_root.mkdir(parents=True, exist_ok=True)

    sample_texts = load_sample_texts(input_path, args.text_column, n=100)

    profiles: list[dict] = []

    for model_id in selected_models:
        spec = MODEL_SPECS.get(model_id)
        if not spec:
            print(f"[SKIP] Unknown model: {model_id}")
            continue

        report_dir = reports_root / model_id
        model_dir = models_root / model_id
        log_path = reports_root / f"{model_id}_train.log"
        report_dir.mkdir(parents=True, exist_ok=True)

        command = [
            args.python,
            spec["script"],
            "--input", args.input,
            "--text-column", args.text_column,
            "--min-class-count", str(args.min_class_count),
            "--test-ratio", str(args.test_ratio),
            "--max-features", str(args.max_features),
            "--model-dir", str(model_dir),
            "--report-dir", str(report_dir),
        ]

        print(f"\n[PROFILE] {spec['label']} ...")
        training_profile = run_training_with_profiling(command, log_path)
        status = "ok" if training_profile["exit_code"] == 0 else "failed"
        print(
            f"  status={status} "
            f"time={training_profile['wall_time_s']}s "
            f"peak_ram={training_profile['peak_ram_mb']}MB "
            f"avg_cpu={training_profile['avg_cpu_pct']}%"
        )

        # Model sizes
        model_sizes = measure_model_sizes(model_dir, TASKS)
        for task, size in model_sizes.items():
            if size:
                print(f"  [{task}] model size: {size} KB")

        # Accuracy metrics
        accuracy: dict[str, dict] = {}
        for task in TASKS:
            acc = load_accuracy_metrics(report_dir, task)
            if acc:
                accuracy[task] = acc
                print(
                    f"  [{task}] accuracy={acc.get('accuracy', '-'):.4f} "
                    f"macro_f1={acc.get('macro_f1', '-'):.4f}"
                )

        # Inference latency
        inference_latency: dict[str, dict] = {}
        for task in TASKS:
            lat = benchmark_inference(
                model_dir, task, sample_texts,
                n_warmup=5, n_calls=args.inference_calls,
            )
            inference_latency[task] = lat
            if lat.get("status") == "ok":
                print(f"  [{task}] inference mean={lat['mean_ms']}ms p95={lat['p95_ms']}ms")

        profiles.append({
            "model_id": model_id,
            "label": spec["label"],
            "tier": spec["tier"],
            "training": training_profile,
            "model_size_kb": model_sizes,
            "accuracy": accuracy,
            "inference_latency": inference_latency,
        })

    # Write outputs
    json_path = reports_root / "resource_profiles.json"
    md_path = reports_root / "resource_profile_report.md"
    write_json_profile(json_path, profiles)
    write_markdown_report(md_path, profiles, args.experiment_name)

    print(f"\nJSON profile : {json_path}")
    print(f"Markdown report: {md_path}")


if __name__ == "__main__":
    main()
