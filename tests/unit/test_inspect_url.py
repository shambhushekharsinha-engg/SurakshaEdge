"""Unit tests for InspectUrlIn schema validation."""
import pytest
from pydantic import ValidationError

from surakshaedge.api.schemas import InspectUrlIn


def test_inspect_url_valid():
    item = InspectUrlIn(url="https://example.com/clip.mp4", max_frames=120)
    assert item.url == "https://example.com/clip.mp4"
    assert item.max_frames == 120


def test_inspect_url_rejects_short_or_out_of_bounds():
    with pytest.raises(ValidationError):
        InspectUrlIn(url="http://", max_frames=120)
    with pytest.raises(ValidationError):
        InspectUrlIn(url="https://example.com/clip.mp4", max_frames=5)
