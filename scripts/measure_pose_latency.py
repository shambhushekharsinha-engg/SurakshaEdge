#!/usr/bin/env python3
"""Measure YOLOv8-Pose latency on YOUR machine and print a table you can paste into the README.

Usage:
    python scripts/measure_pose_latency.py --source path/to/video.mp4 --frames 300
    python scripts/measure_pose_latency.py --source 0 --device 0      # webcam on GPU 0

What it reports (milliseconds, per frame):
    inference  = the model's own forward pass reported by Ultralytics
    total      = predict call plus copying keypoints to numpy (the part our pipeline pays)
Warm-up frames are discarded. Results are saved to JSON together with machine details,
so every number in the README can be traced to a named machine and date.
"""
import argparse
import datetime as dt
import json
import platform
import sys
import time
from pathlib import Path


def pct(values, p):
    s = sorted(values)
    if not s:
        return float("nan")
    k = (len(s) - 1) * p / 100.0
    f = int(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def machine_info(device):
    info = {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "python": sys.version.split()[0],
        "device_requested": str(device),
    }
    try:
        import os
        info["cpu_count"] = os.cpu_count()
    except Exception:
        pass
    try:
        import torch
        info["torch"] = torch.__version__
        info["cuda_available"] = bool(torch.cuda.is_available())
        if torch.cuda.is_available():
            info["gpu"] = torch.cuda.get_device_name(0)
    except Exception:
        info["torch"] = "not installed"
    try:
        import ultralytics
        info["ultralytics"] = ultralytics.__version__
    except Exception:
        info["ultralytics"] = "not installed"
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", required=True, help="video file path or camera index, e.g. 0")
    ap.add_argument("--model", default="models/yolov8n-pose.pt")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--frames", type=int, default=300, help="measured frames after warm-up")
    ap.add_argument("--warmup", type=int, default=30)
    ap.add_argument("--device", default="cpu", help="cpu, or a CUDA index such as 0")
    ap.add_argument("--out", default=None, help="JSON output path")
    args = ap.parse_args()

    try:
        import cv2
        from ultralytics import YOLO
    except ImportError as exc:
        sys.exit(f"Missing dependency: {exc}. Install with: pip install ultralytics opencv-python")

    src = int(args.source) if str(args.source).isdigit() else args.source
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        sys.exit(f"Could not open source: {args.source}")
    if not Path(args.model).exists():
        print(f"Note: {args.model} not found, Ultralytics will try to download it (needs internet).")

    model = YOLO(args.model)
    inference_ms, total_ms = [], []
    n_total = args.warmup + args.frames
    read = 0
    while read < n_total:
        ok, frame = cap.read()
        if not ok:
            if isinstance(src, str):  # loop a file
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, frame = cap.read()
            if not ok:
                break
        t0 = time.perf_counter_ns()
        res = model.predict(frame, imgsz=args.imgsz, device=args.device, verbose=False)[0]
        if res.keypoints is not None and res.keypoints.xy is not None:
            _ = res.keypoints.xy.cpu().numpy()
        t1 = time.perf_counter_ns()
        read += 1
        if read > args.warmup:
            inference_ms.append(float(res.speed.get("inference", float("nan"))))
            total_ms.append((t1 - t0) / 1e6)
    cap.release()

    if not total_ms:
        sys.exit("No frames were measured. Check the source.")

    def row(name, vals):
        return (name, pct(vals, 50), pct(vals, 95), pct(vals, 99), sum(vals) / len(vals))

    rows = [row("inference (model forward pass)", inference_ms), row("total per frame", total_ms)]
    info = machine_info(args.device)
    print()
    print(f"Measured {len(total_ms)} frames after {args.warmup} warm-up frames, imgsz {args.imgsz}")
    print(f"Machine: {info.get('platform')} | {info.get('processor')} | GPU: {info.get('gpu', 'none')} | {dt.date.today()}")
    print()
    print("| Stage | p50 ms | p95 ms | p99 ms | mean ms |")
    print("|---|---|---|---|---|")
    for name, a, b, c, m in rows:
        print(f"| {name} | {a:.1f} | {b:.1f} | {c:.1f} | {m:.1f} |")
    print()
    print(f"Throughput from the total p50: {1000.0 / rows[1][1]:.1f} FPS")

    out = Path(args.out or f"results/latency_{dt.datetime.now():%Y%m%d_%H%M%S}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "date": dt.datetime.now().isoformat(timespec="seconds"),
        "machine": info,
        "settings": {"model": args.model, "imgsz": args.imgsz, "frames": len(total_ms), "warmup": args.warmup, "source": str(args.source)},
        "inference_ms": {"p50": rows[0][1], "p95": rows[0][2], "p99": rows[0][3], "mean": rows[0][4]},
        "total_ms": {"p50": rows[1][1], "p95": rows[1][2], "p99": rows[1][3], "mean": rows[1][4]},
    }, indent=2))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
