"""
SurakshaEdge - Evaluation harness (Phase 0.1)
Replays labelled clips (video + optional matching .wav) and measures:
  - 3-tier classification metrics (ALERT, ADVISORY, NONE; UNCERTAIN excluded)
  - Operational metrics (false alerts/hr, missed-event rate, latency, failure/missing rates)
  - Separated inference vs decode vs end-to-end latency

Usage:
    python eval/run_eval.py --split validation --config configs/cpu.yaml --modality multimodal
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from surakshaedge.eval.metrics import (
    EvaluationRecord,
    compute_classification_metrics,
    compute_latency_stats,
    compute_operational_metrics,
)

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def wilson_interval(k: int, n: int, z: float = 1.96):
    """95% Wilson confidence interval for proportion k/n."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    margin = z * (p * (1 - p) / n + z**2 / (4 * n**2)) ** 0.5 / denom
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def _load_audio_chunks(wav_path: Path, sample_rate: int = 16000, hop_s: float = 0.25) -> List[np.ndarray]:
    """Load a mono WAV file and split into fixed hop_s chunks."""
    if not wav_path.exists():
        return []
    try:
        import soundfile as sf
        pcm, sr = sf.read(str(wav_path), dtype="float32")
        if pcm.ndim > 1:
            pcm = pcm.mean(axis=1)
        if sr != sample_rate and len(pcm) > 0:
            n_target = int(len(pcm) * sample_rate / sr)
            pcm = np.interp(
                np.linspace(0, len(pcm) - 1, n_target),
                np.arange(len(pcm)),
                pcm,
            ).astype(np.float32)
        hop = int(sample_rate * hop_s)
        return [pcm[i: i + hop] for i in range(0, len(pcm), hop) if len(pcm[i: i + hop]) == hop]
    except Exception as exc:
        logger.warning("Could not load audio %s: %s", wav_path, exc)
        return []


class EvalRunner:
    def __init__(
        self,
        config_path: str,
        split: str = "test",
        clips_dir: str = "data/clips",
        modality: str = "multimodal",
        k_threshold: Optional[float] = None,
        s_threshold: Optional[float] = None,
        gate_s: Optional[float] = None,
    ):
        self.split = split
        self.clips_dir = Path(clips_dir)
        self.config_path = config_path
        self.modality = modality
        self.k_threshold = k_threshold
        self.s_threshold = s_threshold
        self.gate_s = gate_s
        self.records: List[EvaluationRecord] = []

    def load_labels(self, labels_path: str = "eval/labels.csv") -> List[Dict]:
        clips: List[Dict] = []
        if not Path(labels_path).exists():
            logger.warning("labels.csv not found at %s", labels_path)
            return clips
        with open(labels_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("split", "") == self.split or self.split == "all":
                    clips.append(row)
        return clips

    def run(self, out_path: Optional[str] = None, labels_path: str = "eval/labels.csv") -> Dict[str, Any]:
        clips = self.load_labels(labels_path)
        if not clips:
            logger.warning("No clips found for split '%s'.", self.split)
            return {"split": self.split, "evaluated": 0, "status": "EMPTY_DATASET"}

        self.records = []
        all_pose_ms: List[float] = []
        all_decode_ms: List[float] = []
        all_e2e_ms: List[float] = []

        for clip in clips:
            cid = clip["clip_id"]
            clip_path = self.clips_dir / f"{cid}.mp4"
            if not clip_path.exists():
                logger.warning("Missing media file: %s", clip_path)
                self.records.append(EvaluationRecord(
                    clip_id=cid,
                    source_id=clip.get("source_id", ""),
                    split=clip.get("split", self.split),
                    expected_tier=clip.get("expected_tier", "NONE"),
                    predicted_tier="NONE",
                    event_start=float(clip.get("onset_s") or clip.get("event_start") or 0.0),
                    event_end=float(clip.get("end_s") or clip.get("event_end") or 0.0),
                    status="MISSING_MEDIA",
                    notes=f"Missing file: {clip_path}",
                ))
                continue

            rec, timing = self._eval_clip(clip, clip_path)
            self.records.append(rec)
            all_pose_ms.extend(timing.get("pose_ms", []))
            all_decode_ms.extend(timing.get("decode_ms", []))
            all_e2e_ms.extend(timing.get("e2e_ms", []))

        cls_metrics = compute_classification_metrics(self.records)
        op_metrics = compute_operational_metrics(self.records)
        evaluated_ok = cls_metrics["evaluated_ok"]
        alert_stats = cls_metrics["per_tier"]["ALERT"]
        none_stats = cls_metrics["per_tier"]["NONE"]

        summary: Dict[str, Any] = {
            "date": dt.datetime.now().isoformat(timespec="seconds"),
            "split": self.split,
            "modality": self.modality,
            "evaluated": evaluated_ok,
            "total_labelled": len(clips),
            "classification": cls_metrics,
            "operational": op_metrics,
            "performance_ms": {
                "model_inference": compute_latency_stats(all_pose_ms),
                "video_decode": compute_latency_stats(all_decode_ms),
                "end_to_end_frame": compute_latency_stats(all_e2e_ms),
            },
            "recall": alert_stats["recall"],
            "far": none_stats["fp"] / none_stats["support"] if none_stats["support"] > 0 else None,
            "clips": [r.to_dict() for r in self.records],
        }

        if out_path:
            out = Path(out_path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(summary, indent=2))
            logger.info("Saved evaluation report to %s", out)
        return summary

    def _eval_clip(self, clip: Dict, clip_path: Path) -> tuple[EvaluationRecord, Dict[str, List[float]]]:
        """Replay a clip with deterministic video timestamps and optional .wav audio."""
        cid = clip["clip_id"]
        expected = clip.get("expected_tier", "NONE")
        onset_s = float(clip.get("onset_s") or clip.get("event_start") or 0.0)
        end_s = float(clip.get("end_s") or clip.get("event_end") or 0.0)

        rec = EvaluationRecord(
            clip_id=cid,
            source_id=clip.get("source_id", ""),
            split=clip.get("split", self.split),
            expected_tier=expected,
            event_start=onset_s,
            event_end=end_s,
            ground_truth=clip.get("class", ""),
        )
        timing: Dict[str, List[float]] = {"pose_ms": [], "decode_ms": [], "e2e_ms": []}

        try:
            import cv2
            import yaml

            sys.path.insert(0, str(Path(__file__).parent.parent.parent))
            from surakshaedge.edge.audio import HOP_S, SAMPLE_RATE, AudioScorer
            from surakshaedge.edge.fusion import FusionGate
            from surakshaedge.edge.kinematics import KinematicsEngine
            from surakshaedge.edge.pose import PoseEstimator

            with open(self.config_path) as f:
                config = yaml.safe_load(f)

            vision_cfg = config.get("vision", {})
            audio_cfg = config.get("audio", {})
            fusion_cfg = config.get("fusion", {})

            pose = None
            if self.modality in ("multimodal", "vision", "fusion"):
                pose = PoseEstimator(
                    model_path=vision_cfg.get("model", "models/yolov8n-pose.pt"),
                    imgsz=vision_cfg.get("imgsz", 640),
                    device="cpu",
                )
                if pose._model is None:
                    rec.status = "MODEL_UNAVAILABLE"
                    rec.notes = "Pose model weights unavailable"
                    return rec, timing

            kinematics = KinematicsEngine(
                weights=vision_cfg.get("weights"),
                k_threshold=self.k_threshold if self.k_threshold is not None else vision_cfg.get("k_threshold", 0.62),
                k_persist_s=vision_cfg.get("k_persist_s", 0.4),
            )
            audio_scorer = AudioScorer(
                model_path=audio_cfg.get("model"),
                s_threshold=self.s_threshold if self.s_threshold is not None else audio_cfg.get("s_threshold", 0.70),
            )
            rec.audio_mode = "energy_fallback_heuristic" if audio_scorer.mode == "energy_fallback" else audio_scorer.mode
            gate = FusionGate(
                gate_s=self.gate_s if self.gate_s is not None else fusion_cfg.get("gate_s", 1.5),
                cooldown_s=fusion_cfg.get("cooldown_s", 10.0),
            )

            audio_chunks = _load_audio_chunks(clip_path.with_suffix(".wav"), SAMPLE_RATE, HOP_S)
            cap = cv2.VideoCapture(str(clip_path))
            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0

            frame_count = 0
            audio_idx = 0
            S_t = 0.0
            best_tier = "NONE"
            first_event_s: Optional[float] = None
            peak_kt = 0.0
            peak_st = 0.0

            while cap.isOpened():
                t_e2e0 = time.perf_counter_ns()
                t_dec0 = time.perf_counter_ns()
                ret, img = cap.read()
                t_dec1 = time.perf_counter_ns()
                if not ret:
                    break
                timing["decode_ms"].append((t_dec1 - t_dec0) / 1e6)

                elapsed_s = frame_count / fps
                ts_ns = int(elapsed_s * 1e9)

                if self.modality in ("multimodal", "audio", "fusion"):
                    while audio_idx < len(audio_chunks) and (audio_idx + 1) * HOP_S <= elapsed_s + 1e-6:
                        sscore = audio_scorer.update(audio_chunks[audio_idx], int((audio_idx + 1) * HOP_S * 1e9))
                        if sscore is not None:
                            S_t = sscore.S_t
                            peak_st = max(peak_st, S_t)
                        audio_idx += 1

                k_flag = False
                K_t = 0.0
                if pose is not None:
                    t_p0 = time.perf_counter_ns()
                    tracks = pose.predict(img, ts_ns)
                    timing["pose_ms"].append((time.perf_counter_ns() - t_p0) / 1e6)
                    kscore = kinematics.update(tracks, ts_ns)
                    K_t = kscore.K_t
                    k_flag = kinematics.flag
                    peak_kt = max(peak_kt, K_t)

                s_flag = audio_scorer.flag if self.modality != "vision" else False
                decision = gate.update(k_flag=k_flag, s_flag=s_flag, K_t=K_t, S_t=S_t, ts_ns=ts_ns)
                timing["e2e_ms"].append((time.perf_counter_ns() - t_e2e0) / 1e6)

                if decision.tier == "ALERT":
                    best_tier = "ALERT"
                    first_event_s = elapsed_s
                    break
                if decision.tier == "ADVISORY" and best_tier == "NONE":
                    best_tier = "ADVISORY"
                    first_event_s = elapsed_s
                frame_count += 1

            cap.release()
            rec.monitoring_duration_s = frame_count / fps
            rec.predicted_tier = best_tier
            rec.visual_evidence = peak_kt >= kinematics.k_threshold
            rec.audio_evidence = peak_st >= audio_scorer.s_threshold
            rec.predicted_event_time = round(first_event_s, 3) if first_event_s is not None else None
            rec.detection_latency_s = max(0.0, first_event_s - onset_s) if first_event_s is not None else None
            rec.confidence = round(max(peak_kt, peak_st), 3)
            return rec, timing

        except Exception as e:
            logger.error("Error evaluating %s: %s", cid, e)
            rec.status = "INFERENCE_ERROR"
            rec.notes = str(e)
            return rec, timing


def main():
    parser = argparse.ArgumentParser(description="SurakshaEdge evaluation harness")
    parser.add_argument("--split", default="test", choices=["dev", "validation", "test", "all"])
    parser.add_argument("--config", default="configs/cpu.yaml")
    parser.add_argument("--clips-dir", default="data/clips")
    parser.add_argument("--modality", default="multimodal", choices=["multimodal", "vision", "audio", "fusion"])
    parser.add_argument("--k-threshold", type=float, default=None)
    parser.add_argument("--s-threshold", type=float, default=None)
    parser.add_argument("--gate-s", type=float, default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    runner = EvalRunner(
        config_path=args.config,
        split=args.split,
        clips_dir=args.clips_dir,
        modality=args.modality,
        k_threshold=args.k_threshold,
        s_threshold=args.s_threshold,
        gate_s=args.gate_s,
    )
    summary = runner.run(out_path=args.out)
    print(json.dumps({k: v for k, v in summary.items() if k != "clips"}, indent=2))


if __name__ == "__main__":
    main()
