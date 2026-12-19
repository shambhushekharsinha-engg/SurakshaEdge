"""Phase 0.17 unit tests for SSRF-safe URL validation and classification."""

from __future__ import annotations

from api.url_safety import validate_and_classify_url


def test_direct_mp4_allowed():
    res = validate_and_classify_url("https://example.com/clip.mp4")
    assert res.allowed is True
    assert res.classification == "supported_direct_media"


def test_youtube_classified_as_platform():
    res = validate_and_classify_url("https://www.youtube.com/watch?v=9sgeDnRWkqA")
    assert res.allowed is True
    assert res.classification == "supported_platform_integration"


def test_ssrf_localhost_and_private_ip_blocked():
    assert validate_and_classify_url("http://localhost:8000/secret").classification == "blocked_ssrf"
    assert validate_and_classify_url("http://127.0.0.1/admin").classification == "blocked_ssrf"
    assert validate_and_classify_url("http://169.254.169.254/latest/meta-data/").classification == "blocked_ssrf"
    assert validate_and_classify_url("http://10.0.0.1/internal.mp4").classification == "blocked_ssrf"


def test_unsupported_scheme_and_html_page_rejected():
    assert validate_and_classify_url("file:///etc/passwd").classification == "invalid_url"
    assert validate_and_classify_url("https://example.com/about").classification == "unsupported_page_url"
