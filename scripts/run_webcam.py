"""Standalone real-time local webcam runner for SurakshaEdge (volatile RAM only)."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main() -> None:
    parser = argparse.ArgumentParser(description="SurakshaEdge Real-Time Webcam Sentinel")
    parser.add_argument("--camera", type=int, default=0, help="OpenCV camera index (default 0)")
    args = parser.parse_args()

    import cv2

    from edge.fusion import FusionGate
    from edge.kinematics import KinematicsEngine
    from edge.pose import PoseEstimator

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open webcam index {args.camera}")

    pose = PoseEstimator()
    kin = KinematicsEngine()
    fusion = FusionGate()
    print("SurakshaEdge Webcam Sentinel started (press 'q' to quit)...")

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            ts_ns = time.monotonic_ns()
            poses = pose.predict(frame, ts_ns)
            k_res = kin.update(poses, ts_ns) if poses else None
            k_score = float(getattr(k_res, "k_t", 0.0)) if k_res is not None else 0.0
            k_flag = bool(k_score >= 0.62)
            decision = fusion.update(
                k_flag=k_flag, s_flag=False, K_t=k_score, S_t=0.0, ts_ns=ts_ns
            )
            if decision.tier in ("ALERT", "ADVISORY"):
                print(f"[{decision.tier}] K_t={k_score:.2f} persons={len(poses) if poses else 0}")
            cv2.putText(
                frame,
                f"SurakshaEdge | {decision.tier} | K={k_score:.2f}",
                (16, 36),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 0, 255) if decision.tier == "ALERT" else (0, 255, 0),
                2,
            )
            try:
                cv2.imshow("SurakshaEdge Webcam", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            except cv2.error:
                pass
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        try:
            cv2.destroyAllWindows()
        except cv2.error:
            pass


if __name__ == "__main__":
    main()
