"""Close-contact flag Q_p, corrected.

Old behaviour (README): IoU >= 0.15 OR centroid distance < 1.2 torso lengths.
That fires for any two people standing together (friends, queues, dancing), which gives K_t a free 0.30.
New behaviour: boxes must overlap AND the people must be closing on each other quickly.
"""


def bbox_iou(a, b):
    """a, b are (x1, y1, x2, y2) in pixels."""
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return float(inter / union) if union > 0 else 0.0


def contact_flag(box_a, box_b, dist_prev, dist_now, dt, torso_len, iou_thr=0.15, closing_thr=0.5):
    """Return 1.0 only if the boxes overlap AND centroids close faster than closing_thr torso-lengths per second.

    dist_prev, dist_now: centroid distance in pixels at the previous and current frame.
    dt: seconds between those frames. torso_len: torso length in pixels (the scale reference).
    """
    if dt <= 0 or torso_len <= 0:
        return 0.0
    closing = (dist_prev - dist_now) / (dt * torso_len)
    if bbox_iou(box_a, box_b) >= iou_thr and closing >= closing_thr:
        return 1.0
    return 0.0
