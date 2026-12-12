"""
SurakshaEdge - Evaluation harness
Replays labelled clips (video + optional matching .wav) and measures recall, FAR, latency.
Usage:
    python eval/run_eval.py --split validation --config configs/cpu.yaml
    python eval/run_eval.py --split dev --k-threshold 0.60 --s-threshold 0.65 --out results/eval_dev.json
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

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
        k_threshold: Optional[float] = None,
        s_threshold: Optional[float] = None,
        gate_s: Optional[float] = None,
    ):
        self.split = split
        self.clips_dir = Path(clips_dir)
        self.config_path = config_path
        self.k_threshold = k_threshold
        self.s_threshold = s_threshold
        self.gate_s = gate_s
        self.results: List[Dict[str, Any]] = []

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

    def run(self, out_path: Optional[str] = None) -> Dict[str, Any]:
        clips = self.load_labels()
        if not clips:
            logger.warning("No clips found for split '%s'.", self.split)
            self._show_simulation_summary()
            return {"split": self.split, "evaluated": 0}

        tp = fp = fn = tn = 0
        latencies: List[float] = []

        for clip in clips:
            clip_path = self.clips_dir / f"{clip['clip_id']}.mp4"
            expected = clip["expected_tier"]

            if not clip_path.exists():
                logger.warning("Clip not found: %s (skipping)", clip_path)
                continue

            result = self._eval_clip(clip, clip_path)
            self.results.append(result)

            got_alert = result.get("detected_tier") == "ALERT"
            if expected == "ALERT":
                if got_alert:
                    tp += 1
                    if result.get("latency_s") is not None:
                        latencies.append(result["latency_s"])
                else:
                    fn += 1
            elif expected == "NONE":
                if got_alert:
                    fp += 1
                else:
                    tn += 1

        if not self.results:
            self._show_simulation_summary()
            return {"split": self.split, "evaluated": 0, "total_labelled": len(clips)}

        total_pos = tp + fn
        total_neg = fp + tn
        recall = tp / total_pos if total_pos > 0 else 0.0
        far = fp / total_neg if total_neg > 0 else 0.0
        recall_ci = wilson_interval(tp, total_pos)
        far_ci = wilson_interval(fp, total_neg)
        lat_arr = np.array(latencies) if latencies else np.array([0.0])

        print("\n" + "=" * 60)
        print("SURAKSHAEDGE EVALUATION RESULTS")
        print("=" * 60)
        print(f"Split: {self.split}")
        print(f"Clips evaluated: {len(self.results)} / {len(clips)}")
        print(f"\nRecall (event-level): {recall:.1%} [{recall_ci[0]:.1%}, {recall_ci[1]:.1%}] (target >=85%)")
        print(f"False Alarm Rate:     {far:.1%} [{far_ci[0]:.1%}, {far_ci[1]:.1%}] (target <5%)")
        print(f"TP: {tp}  FP: {fp}  FN: {fn}  TN: {tn}")
        if latencies:
            print(f"Latency to alert: median={np.median(lat_arr):.2f}s p95={np.percentile(lat_arr, 95):.2f}s")
        print("=" * 60)

        summary = {
            "date": dt.datetime.now().isoformat(timespec="seconds"),
            "split": self.split,
            "evaluated": len(self.results),
            "total_labelled": len(clips),
            "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "recall": recall, "recall_ci_95": list(recall_ci),
            "far": far, "far_ci_95": list(far_ci),
            "clips": self.results,
        }
        if out_path:
            out = Path(out_path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(summary, indent=2))
            logger.info("Saved evaluation report to %s", out)
        return summary

    def _eval_clip(self, clip: Dict, clip_path: Path) -> Dict[str, Any]:
        """Replay a clip with deterministic video timestamps and optional .wav audio."""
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

            pose = PoseEstimator(
                model_path=vision_cfg.get("model", "models/yolov8n-pose.pt"),
                imgsz=vision_cfg.get("imgsz", 640),
                device="cpu",
            )
            kinematics = KinematicsEngine(
                weights=vision_cfg.get("weights"),
                k_threshold=self.k_threshold if self.k_threshold is not None else vision_cfg.get("k_threshold", 0.62),
                k_persist_s=vision_cfg.get("k_persist_s", 0.4),
            )
            audio_scorer = AudioScorer(
                model_path=audio_cfg.get("model"),
                s_threshold=self.s_threshold if self.s_threshold is not None else audio_cfg.get("s_threshold", 0.70),
            )
            gate = FusionGate(
                gate_s=self.gate_s if self.gate_s is not None else fusion_cfg.get("gate_s", 1.5),
                cooldown_s=fusion_cfg.get("cooldown_s", 10.0),
            )

            audio_chunks = _load_audio_chunks(clip_path.with_suffix(".wav"), SAMPLE_RATE, HOP_S)
            cap = cv2.VideoCapture(str(clip_path))
            fps = cap.get(cv2.CAP_PROP_FPS)
            if not fps or fps <= 0:
                fps = 25.0

            onset_s = float(clip.get("onset_s") or 0.0)
            frame_count = 0
            audio_idx = 0
            S_t = 0.0
            best_tier = "NONE"
            first_alert_s: Optional[float] = None
            peak_kt = 0.0
            peak_st = 0.0

            while cap.isOpened():
                ret, img = cap.read()
                if not ret:
                    break
                elapsed_s = frame_count / fps
                ts_ns = int(elapsed_s * 1e9)

                # Advance audio scorer in 0.25s hops synced to video clock
                while audio_idx < len(audio_chunks) and (audio_idx + 1) * HOP_S <= elapsed_s + 1e-6:
                    sscore = audio_scorer.update(audio_chunks[audio_idx], int((audio_idx + 1) * HOP_S * 1e9))
                    if sscore is not None:
                        S_t = sscore.S_t
                        peak_st = max(peak_st, S_t)
                    audio_idx += 1

                tracks = pose.predict(img, ts_ns)
                kscore = kinematics.update(tracks, ts_ns)
                peak_kt = max(peak_kt, kscore.K_t)
                decision = gate.update(
                    k_flag=kinematics.flag,
                    s_flag=audio_scorer.flag,
                    K_t=kscore.K_t,
                    S_t=S_t,
                    ts_ns=ts_ns,
                )
                if decision.tier == "ALERT":
                    cap.release()
                    return {
                        "clip_id": clip["clip_id"],
                        "expected_tier": clip["expected_tier"],
                        "detected_tier": "ALERT",
                        "latency_s": max(0.0, elapsed_s - onset_s),
                        "K_t": round(peak_kt, 3),
                        "S_t": round(peak_st, 3),
                    }
                if decision.tier == "ADVISORY":
                    best_tier = "ADVISORY"
                    if first_alert_s is None:
                        first_alert_s = elapsed_s
                frame_count += 1

            cap.release()
            return {
                "clip_id": clip["clip_id"],
                "expected_tier": clip["expected_tier"],
                "detected_tier": best_tier,
                "latency_s": max(0.0, first_alert_s - onset_s) if first_alert_s is not None else None,
                "K_t": round(peak_kt, 3),
                "S_t": round(peak_st, 3),
            }
        except Exception as e:
            logger.error("Error evaluating %s: %s", clip["clip_id"], e)
            return {
                "clip_id": clip["clip_id"],
                "expected_tier": clip["expected_tier"],
                "detected_tier": "ERROR",
                "error": str(e),
            }

    def _show_simulation_summary(self):
        print("\nNo matching .mp4 clips found on disk. Place recorded clips in data/clips/")
        print("Expected naming: CLASS_SESSION_SCENE_TAKE.mp4 (plus optional .wav)")
        print("Example: POS_S01_gate_T01.mp4")


def main():
    parser = argparse.ArgumentParser(description="SurakshaEdge evaluation harness")
    parser.add_argument("--split", default="test", choices=["dev", "validation", "test", "all"])
    parser.add_argument("--config", default="configs/cpu.yaml")
    parser.add_argument("--clips-dir", default="data/clips")
    parser.add_argument("--k-threshold", type=float, default=None, help="Override vision K_t threshold")
    parser.add_argument("--s-threshold", type=float, default=None, help="Override audio S_t threshold")
    parser.add_argument("--gate-s", type=float, default=None, help="Override temporal gate window (s)")
    parser.add_argument("--out", default=None, help="Optional JSON output report path")
    args = parser.parse_args()

    runner = EvalRunner(
        config_path=args.config,
        split=args.split,
        clips_dir=args.clips_dir,
        k_threshold=args.k_threshold,
        s_threshold=args.s_threshold,
        gate_s=args.gate_s,
    )
    runner.run(out_path=args.out)


if __name__ == "__main__":
    main()
