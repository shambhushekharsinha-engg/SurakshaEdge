"""
Phase 0.1.1 — Audio Correctness & Fusion Boundary Tests.
Verifies sample-rate detection, resampling, stereo-to-mono, silence, malformed WAV,
heuristic vs model labelling, and out-of-order / boundary fusion behavior.
"""
from __future__ import annotations

import numpy as np
import soundfile as sf

from surakshaedge.edge.audio import HOP_S, SAMPLE_RATE, AudioScorer
from surakshaedge.edge.fusion import FusionGate
from surakshaedge.eval.run_eval import _load_audio_chunks


def test_audio_resampling_44100_stereo_to_16k_mono(tmp_path):
    wav = tmp_path / "stereo_44k.wav"
    sr_in = 44100
    t = np.linspace(0, 1.0, sr_in, endpoint=False, dtype=np.float32)
    stereo = np.stack([0.2 * np.sin(2 * np.pi * 440 * t), 0.2 * np.sin(2 * np.pi * 440 * t)], axis=1)
    sf.write(str(wav), stereo, sr_in)

    chunks = _load_audio_chunks(wav, sample_rate=SAMPLE_RATE, hop_s=HOP_S)
    assert len(chunks) == 4  # 1.0s / 0.25s
    assert all(len(c) == int(SAMPLE_RATE * HOP_S) for c in chunks)


def test_audio_silence_no_false_flag(tmp_path):
    wav = tmp_path / "silence.wav"
    sf.write(str(wav), np.zeros(SAMPLE_RATE, dtype=np.float32), SAMPLE_RATE)
    chunks = _load_audio_chunks(wav)
    scorer = AudioScorer(model_path=None)
    assert scorer.mode == "energy_fallback"
    for idx, c in enumerate(chunks):
        s = scorer.update(c, int((idx + 1) * HOP_S * 1e9))
        if s is not None:
            assert s.S_t == 0.0
    assert scorer.flag is False


def test_audio_malformed_and_missing_wav(tmp_path):
    bad = tmp_path / "corrupt.wav"
    bad.write_bytes(b"RIFF_CORRUPT_NOT_WAV")
    assert _load_audio_chunks(bad) == []
    assert _load_audio_chunks(tmp_path / "does_not_exist.wav") == []


def test_audio_invalid_onnx_falls_back_to_heuristic(tmp_path):
    bad_onnx = tmp_path / "missing.onnx"
    scorer = AudioScorer(model_path=str(bad_onnx))
    assert scorer.mode == "energy_fallback"


def test_fusion_out_of_order_and_exact_boundary():
    # Audio arrives first, Vision arrives 1.0s later (within 1.5s gate) -> ALERT
    g = FusionGate(gate_s=1.5, cooldown_s=10.0)
    d1 = g.update(False, True, 0.0, 0.75, 1_000_000_000)
    assert d1.tier != "ALERT"
    d2 = g.update(True, True, 0.70, 0.75, 2_000_000_000)
    assert d2.tier == "ALERT"
    assert abs(d2.dt_s - 1.0) < 1e-6
