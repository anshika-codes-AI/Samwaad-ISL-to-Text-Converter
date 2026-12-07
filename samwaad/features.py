"""Raw landmarks -> model input features, plus training-time augmentation.

Shared by train_transformer.py and the backend so live predictions see exactly the
same features as training. Raw layout per frame (115 points, see config):
  0-32 pose | 33-53 left hand | 54-74 right hand | 75-114 lips (config.FACE_SUBSET)
"""

import numpy as np

from samwaad import config

LH = slice(33, 54)
RH = slice(54, 75)
FACE = slice(75, 75 + len(config.FACE_SUBSET))

# Points the model sees: nose, shoulders, elbows, wrists, hips + both hands + lips.
POSE_SEL = [0, 11, 12, 13, 14, 15, 16, 23, 24]
SEL = POSE_SEL + list(range(33, 75)) + list(range(75, 75 + len(config.FACE_SUBSET)))
N_SEL = len(SEL)  # 91
# Within SEL: hands are at these positions
SEL_LH = slice(len(POSE_SEL), len(POSE_SEL) + 21)
SEL_RH = slice(len(POSE_SEL) + 21, len(POSE_SEL) + 42)

# pos (91*2) + hand-local (42*2) + velocity (91*2) + [left present, right present, frame]
FEATURE_DIM = N_SEL * 2 + 42 * 2 + N_SEL * 2 + 3  # 451


# ---------------------------------------------------------------------------
# Features
# ---------------------------------------------------------------------------

def _nanmedian(a, default):
    a = a[np.isfinite(a)]
    return float(np.median(a)) if a.size else default


def trim_idle(raw, margin=2):
    """Drop frames before the first and after the last frame with a visible hand."""
    has_hand = np.isfinite(raw[:, 33:75, 0]).any(axis=1)
    idx = np.flatnonzero(has_hand)
    if idx.size == 0:
        return raw
    return raw[max(0, idx[0] - margin): idx[-1] + 1 + margin]


def _resample(x, length):
    if len(x) == length:
        return x
    idx = np.linspace(0, len(x) - 1, length).round().astype(int)
    return x[idx]


def build_features(raw, max_len=config.MAX_LEN):
    """(frames, 115, 3) raw -> (max_len, FEATURE_DIM) float32. Padded rows are all zeros."""
    raw = trim_idle(np.asarray(raw, dtype=np.float32))
    xy = raw[:, :, :2]

    # Centre on the mid-shoulder point and scale by shoulder width (per clip, robust).
    mid = (xy[:, 11] + xy[:, 12]) / 2
    cx = _nanmedian(mid[:, 0], _nanmedian(xy[..., 0], 0.5))
    cy = _nanmedian(mid[:, 1], _nanmedian(xy[..., 1], 0.5))
    width = np.linalg.norm(xy[:, 11] - xy[:, 12], axis=-1)
    scale = _nanmedian(width, 0.3)
    scale = scale if scale > 1e-4 else 0.3
    pts = (xy[:, SEL] - np.array([cx, cy], dtype=np.float32)) / scale  # (T, 91, 2)

    # Hand shape relative to the wrist, scaled by hand size.
    def local(hand):
        wrist = hand[:, :1]
        size = _nanmedian(np.linalg.norm(hand[:, 9] - hand[:, 0], axis=-1), 0.0)
        size = size if size > 1e-4 else 1.0
        return (hand - wrist) / size

    lh, rh = pts[:, SEL_LH], pts[:, SEL_RH]
    hand_local = np.concatenate([local(lh), local(rh)], axis=1)  # (T, 42, 2)

    T = len(pts)
    pos = pts.reshape(T, -1)
    vel = np.zeros_like(pos)
    vel[1:] = pos[1:] - pos[:-1]
    flags = np.stack([
        np.isfinite(lh[:, 0, 0]).astype(np.float32),
        np.isfinite(rh[:, 0, 0]).astype(np.float32),
        np.ones(T, dtype=np.float32),  # guarantees real frames are never all-zero
    ], axis=1)

    feat = np.concatenate([pos, hand_local.reshape(T, -1), vel, flags], axis=1)
    feat = np.nan_to_num(feat, nan=0.0, posinf=0.0, neginf=0.0)
    feat = np.clip(feat, -10, 10)

    if T > max_len:
        feat = _resample(feat, max_len)
    out = np.zeros((max_len, FEATURE_DIM), dtype=np.float32)
    out[: len(feat)] = feat
    return out


# ---------------------------------------------------------------------------
# Augmentation (training only), applied to raw landmarks before build_features
# ---------------------------------------------------------------------------

def _pose_flip_perm():
    perm = list(range(33))
    pairs = [(1, 4), (2, 5), (3, 6), (7, 8), (9, 10), (11, 12), (13, 14), (15, 16), (17, 18),
             (19, 20), (21, 22), (23, 24), (25, 26), (27, 28), (29, 30), (31, 32)]
    for a, b in pairs:
        perm[a], perm[b] = b, a
    return perm


def _lip_flip_perm():
    # Mirror pairs within config.FACE_SUBSET (outer upper, outer lower, inner upper, inner lower).
    perm = list(range(40))
    pairs = [(0, 10), (1, 9), (2, 8), (3, 7), (4, 6),
             (11, 19), (12, 18), (13, 17), (14, 16),
             (21, 29), (22, 28), (23, 27), (24, 26), (20, 39),
             (30, 38), (31, 37), (32, 36), (33, 35)]
    for a, b in pairs:
        perm[a], perm[b] = b, a
    return perm


FLIP_PERM = np.array(
    _pose_flip_perm() + list(range(54, 75)) + list(range(33, 54)) + [75 + i for i in _lip_flip_perm()]
)


def augment(raw, rng):
    """Random, label-preserving changes to a raw clip (frames, 115, 3)."""
    x = np.array(raw, dtype=np.float32, copy=True)

    # Mirror: the signer's other hand. Swap hands, body sides and lips, flip x.
    if rng.random() < 0.5:
        x = x[:, FLIP_PERM]
        x[..., 0] = 1.0 - x[..., 0]

    # Small rotation, scale (with slight aspect change), shear and shift.
    if rng.random() < 0.8:
        a = np.deg2rad(rng.uniform(-12, 12))
        s = rng.uniform(0.85, 1.15)
        sx, sy = s * rng.uniform(0.95, 1.05), s * rng.uniform(0.95, 1.05)
        sh = rng.uniform(-0.1, 0.1)
        m = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]) @ np.array([[sx, sh], [0, sy]])
        xy = x[..., :2] - 0.5
        x[..., :2] = xy @ m.T.astype(np.float32) + 0.5 + rng.uniform(-0.05, 0.05, size=2).astype(np.float32)

    # Speed: play the sign a bit faster or slower.
    if rng.random() < 0.6:
        new_len = max(4, int(round(len(x) * rng.uniform(0.8, 1.25))))
        x = _resample(x, new_len)

    # Dropped frames (camera hiccups).
    if rng.random() < 0.4 and len(x) > 10:
        keep = rng.random(len(x)) > rng.uniform(0.0, 0.15)
        if keep.sum() >= 4:
            x = x[keep]

    # Missing fingers / brief hand-tracking loss.
    if rng.random() < 0.3:
        hand = 33 if rng.random() < 0.5 else 54
        fingers = rng.choice(np.arange(1, 21), size=rng.integers(2, 6), replace=False)
        x[:, hand + fingers] = np.nan
    if rng.random() < 0.15 and len(x) > 8:
        hand = slice(33, 54) if rng.random() < 0.5 else slice(54, 75)
        span = rng.integers(1, max(2, len(x) // 5))
        start = rng.integers(0, len(x) - span)
        x[start: start + span, hand] = np.nan

    # Tiny jitter.
    if rng.random() < 0.5:
        x[..., :2] += rng.normal(0, 0.003, size=x[..., :2].shape).astype(np.float32)

    return x
