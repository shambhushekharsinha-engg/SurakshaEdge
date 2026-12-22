"""Phase 0.17: SSRF-safe URL validation and source classification."""

from __future__ import annotations

import ipaddress
import urllib.parse
from dataclasses import dataclass

DIRECT_MEDIA_EXTS = (".mp4", ".mov", ".mkv", ".avi", ".webm", ".m3u8", ".mpd")
RTSP_SCHEMES = ("rtsp", "rtsps")
PLATFORM_HOSTS = ("youtube.com", "www.youtube.com", "youtu.be", "m.youtube.com")
BLOCKED_HOSTNAMES = ("localhost", "metadata.google.internal")


@dataclass
class UrlClassification:
    allowed: bool
    classification: str  # supported_direct_media | supported_rtsp_stream | supported_platform_integration | unsupported_page_url | invalid_url | blocked_ssrf
    reason: str = ""
    hint: str = ""


def validate_and_classify_url(url: str) -> UrlClassification:
    """Validate URL against SSRF rules and classify source type."""
    raw = (url or "").strip()
    if not raw:
        return UrlClassification(False, "invalid_url", "empty_url", "Paste a direct video URL (.mp4, .webm, .m3u8) or RTSP stream.")

    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("http", "https") + RTSP_SCHEMES:
        return UrlClassification(
            False,
            "invalid_url",
            f"unsupported_scheme:{parsed.scheme}",
            "Supported schemes: http://, https://, rtsp://, rtsps://.",
        )

    host = (parsed.hostname or "").lower()
    if not host:
        return UrlClassification(False, "invalid_url", "missing_hostname")

    if host in BLOCKED_HOSTNAMES:
        return UrlClassification(
            False,
            "blocked_ssrf",
            "blocked_hostname",
            "Loopback/internal hosts are blocked for SSRF safety. Use Local File Upload for local clips.",
        )

    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
            return UrlClassification(
                False,
                "blocked_ssrf",
                "private_or_internal_ip",
                "Private/internal IPs are blocked for SSRF safety. Use Local File Upload for LAN clips.",
            )
    except ValueError:
        pass

    if parsed.scheme in RTSP_SCHEMES:
        return UrlClassification(
            True,
            "supported_rtsp_stream",
            "rtsp_stream_scheme",
            "RTSP streams are decoded server-side via OpenCV/FFmpeg and proxied as MJPEG (browsers cannot play RTSP natively).",
        )

    path_lower = (parsed.path or "").lower()
    if path_lower.endswith((".m3u8", ".mpd")):
        return UrlClassification(
            True,
            "supported_direct_media",
            "adaptive_stream_manifest",
            "HLS/DASH stream fetched server-side to bypass browser CORS restrictions.",
        )
    if path_lower.endswith(DIRECT_MEDIA_EXTS):
        return UrlClassification(
            True,
            "supported_direct_media",
            "direct_media_extension",
            "Direct video URL fetched server-side (bypasses browser CORS).",
        )
    if host in PLATFORM_HOSTS:
        return UrlClassification(
            True,
            "supported_platform_integration",
            "youtube_platform_host",
            "Watch-page URL is not a raw stream. Requires yt-dlp on server; otherwise download and use Local File Upload.",
        )
    return UrlClassification(
        False,
        "unsupported_page_url",
        "not_direct_media_or_supported_platform",
        "HTML watch pages are not raw video streams. Provide a direct .mp4/.webm/.m3u8/rtsp URL or use Local File Upload.",
    )
