"""Unit tests for optional privacy face-blurring in edge/privacy.py."""
import numpy as np

from surakshaedge.edge.privacy import PrivacyManager, blur_face_regions


def test_blur_face_regions_preserves_shape():
    img = np.zeros((240, 320, 3), dtype=np.uint8)
    out = blur_face_regions(img)
    assert out.shape == img.shape
    assert out.dtype == img.dtype


def test_privacy_manager_with_blur_faces_enabled():
    pm = PrivacyManager(buffer_s=1.0, fps_estimate=10.0, blur_faces=True)
    img = np.zeros((240, 320, 3), dtype=np.uint8)
    pm.push_frame(img, 1_000_000_000)
    assert len(pm._ring.snapshot()) == 1
