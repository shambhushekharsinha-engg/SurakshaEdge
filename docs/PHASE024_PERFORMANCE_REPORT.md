# Phase 0.24: Performance Report
- Bounded latency ring buffer (`deque(maxlen=200)`) added to `api/webcam.py` computing real `avg_latency_ms`, `p50_latency_ms`, and `p95_latency_ms`.
- Live hardware FPS/latency benchmarks under sustained load remain `NOT_TESTED` in CI.
