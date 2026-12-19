"""Phase 0.17: SSRF-safe URL validation and source classification."""

from __future__ import annotations

import ipaddress
import urllib.parse
from dataclasses import dataclass

DIRECT_MEDIA_EXTS = (".mp4", ".mov", ".mkv", ".avi", ".webm")
PLATFORM_HOSTS = ("youtube.com", "www.youtube.com", "youtu.be", "m.youtube.com")
BLOCKED_HOSTNAMES = ("localhost", "metadata.google.internal")


@dataclass
class UrlClassification:
    allowed: bool
    classification: str  # supported_direct_media | supported_platform_integration | unsupported_page_url | invalid_url | blocked_ssrf
    reason: str = ""


def validate_and_classify_url(url: str) -> UrlClassification:
    """Validate URL against SSRF rules and classify source type."""
    raw = (url or "").strip()
    if not raw:
        return UrlClassification(False, "invalid_url", "empty_url")

    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("http", "https"):
        return UrlClassification(False, "invalid_url", f"unsupported_scheme:{parsed.scheme}")

    host = (parsed.hostname or "").lower()
    if not host:
        return UrlClassification(False, "invalid_url", "missing_hostname")

    if host in BLOCKED_HOSTNAMES:
        return UrlClassification(False, "blocked_ssrf", "blocked_hostname")

    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
            return UrlClassification(False, "blocked_ssrf", "private_or_internal_ip")
    except ValueError:
        pass

    path_lower = (parsed.path or "").lower()
    if path_lower.endswith(DIRECT_MEDIA_EXTS):
        return UrlClassification(True, "supported_direct_media", "direct_media_extension")
    if host in PLATFORM_HOSTS:
        return UrlClassification(True, "supported_platform_integration", "youtube_platform_host")
    return UrlClassification(False, "unsupported_page_url", "not_direct_media_or_supported_platform")
