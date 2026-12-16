"""
SurakshaEdge - Performance benchmark (Phase 0.1)
Separates synthetic smoke benchmarks from real-media benchmarks and fails cleanly
if required model weights are unavailable (never reports 0 ms pose latency as valid).

Usage:
    python eval/benchmark.py --frames 300 --device cpu --out results/benchmark_smoke.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import platform
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

from surakshaedge.eval.metrics import compute_latency_stats

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def _env_metadata() -> Dict[str, Any]:
    meta: Dict[str, Any] = {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "python": sys.version.split()[0],
    }
    for pkg in ("torch", "ultralytics", "onnxruntime"):
        try:
            mod = __import__(pkg)
            meta[pkg] = getattr(mod, "__version__", "installed")
        except ImportError:
            meta[pkg] = "not_installed"
    return meta


def run_benchmark(
    n_frames: int = 1000,
    device: str = "cpu",
    warmup: int = 100,
    imgsz: int = 640,
    out_path: Optional[str] = None,
) -> Dict[str, Any]:
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    from surakshaedge.edge.audio import SAMPLE_RATE, AudioScorer
    from surakshaedge.edge.fusion import FusionGate
    from surakshaedge.edge.kinematics import KinematicsEngine
    from surakshaedge.edge.pose import PoseEstimator

    model_path = "models/yolov8s-pose.pt" if device == "cuda" else "models/yolov8n-pose.pt"
    pose = PoseEstimator(model_path=model_path, imgsz=imgsz, device=device)

    if pose._model is None:
        result = {
            "status": "INVALID_MODEL_UNAVAILABLE",
            "input_type": "synthetic_smoke",
            "date": dt.datetime.now().isoformat(timespec="seconds"),
            "model_path": model_path,
            "device": device,
            "imgsz": imgsz,
            "environment": _env_metadata(),
            "error": f"Required pose model unavailable at {model_path}",
        }
        logger.error("Benchmark invalid: %s", result["error"])
        if out_path:
            Path(out_path).parent.mkdir(parents=True, exist_ok=True)
            Path(out_path).write_text(json.dumps(result, indent=2))
        return result

    kinematics = KinematicsEngine()
    audio = AudioScorer()
    gate = FusionGate()

    rng = np.random.default_rng(seed=42)
    frame = rng.integers(0, 255, (480, 640, 3), dtype=np.uint8)
    achunk = (rng.standard_normal(int(0.25 * SAMPLE_RATE)) * 0.01).astype(np.float32)

    times: dict = {s: [] for s in ("pose", "kinematics", "audio", "fusion", "total")}
    logger.info("Warm-up: %d frames …", warmup)
    for _ in range(warmup):
        pose.predict(frame, time.monotonic_ns())

    S_t = 0.0
    S_flag = False
    for _ in range(n_frames):
        ts = time.monotonic_ns()
        t_all = time.perf_counter_ns()

        t0 = time.perf_counter_ns()
        tracks = pose.predict(frame, ts)
        times["pose"].append((time.perf_counter_ns() - t0) / 1e6)

        t0 = time.perf_counter_ns()
        kscore = kinematics.update(tracks, ts)
        times["kinematics"].append((time.perf_counter_ns() - t0) / 1e6)

        t0 = time.perf_counter_ns()
        r = audio.update(achunk, ts)
        if r:
            S_t = r.S_t
            S_flag = audio.flag
        times["audio"].append((time.perf_counter_ns() - t0) / 1e6)

        t0 = time.perf_counter_ns()
        gate.update(kinematics.flag, S_flag, kscore.K_t, S_t, ts)
        times["fusion"].append((time.perf_counter_ns() - t0) / 1e6)

        times["total"].append((time.perf_counter_ns() - t_all) / 1e6)

    stages = {k: compute_latency_stats(v) for k, v in times.items()}
    total_sum_s = sum(times["total"]) / 1000.0
    fps = round(n_frames / total_sum_s, 2) if total_sum_s > 0 else None

    result = {
        "status": "OK",
        "input_type": "synthetic_smoke",
        "note": "Synthetic random-tensor smoke benchmark; NOT real-world accuracy or media latency.",
        "date": dt.datetime.now().isoformat(timespec="seconds"),
        "model_path": model_path,
        "device": device,
        "imgsz": imgsz,
        "frames": n_frames,
        "warmup": warmup,
        "fps": fps,
        "stages_ms": stages,
        "environment": _env_metadata(),
    }
    if out_path:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(json.dumps(result, indent=2))
    return result


def main():
    p = argparse.ArgumentParser(description="SurakshaEdge performance benchmark")
    p.add_argument("--frames", type=int, default=1000)
    p.add_argument("--device", default="cpu")
    p.add_argument("--warmup", type=int, default=100)
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--out", default=None)
    args = p.parse_args()
    res = run_benchmark(
        n_frames=args.frames,
        device=args.device,
        warmup=args.warmup,
        imgsz=args.imgsz,
        out_path=args.out,
    )
    print(json.dumps(res, indent=2))
    raise SystemExit(0 if res["status"] == "OK" else 1)


if __name__ == "__main__":
    main()
