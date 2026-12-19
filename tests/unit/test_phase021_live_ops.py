"""Phase 0.21 unit tests for URL validation endpoint and end-to-end API wiring."""

from __future__ import annotations

from api.video_upload import UrlValidateIn, api_validate_url


def test_validate_url_endpoint_allows_direct_mp4():
    res = api_validate_url(UrlValidateIn(url="https://example.com/sample.mp4"))
    assert res["allowed"] is True
    assert res["classification"] == "supported_direct_media"
    assert res["stage"] == "url_validation_only"


def test_validate_url_endpoint_blocks_ssrf_localhost():
    res = api_validate_url(UrlValidateIn(url="http://127.0.0.1:8000/secret"))
    assert res["allowed"] is False
    assert res["classification"] == "blocked_ssrf"
