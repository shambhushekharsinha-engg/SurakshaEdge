"""Unit tests for the evaluation harness (eval/run_eval.py)."""
from surakshaedge.eval.run_eval import EvalRunner, wilson_interval


def test_wilson_interval_bounds():
    lo, hi = wilson_interval(0, 0)
    assert (lo, hi) == (0.0, 0.0)

    lo, hi = wilson_interval(11, 12)
    assert 0.60 < lo < 0.70
    assert 0.95 < hi <= 1.0


def test_eval_runner_load_labels():
    runner = EvalRunner(config_path="configs/cpu.yaml", split="dev")
    clips = runner.load_labels("eval/labels.csv")
    assert len(clips) >= 1
    assert all(c["split"] == "dev" for c in clips)


def test_eval_runner_no_clips_returns_zero(tmp_path):
    runner = EvalRunner(config_path="configs/cpu.yaml", split="dev", clips_dir=str(tmp_path))
    summary = runner.run()
    assert summary["evaluated"] == 0
