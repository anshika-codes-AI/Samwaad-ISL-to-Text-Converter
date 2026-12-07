"""Explainable AI for the v2 model: why did it pick this word?

Occlusion analysis (model-agnostic, runs in one batched pass per ensemble member):
  * Body parts: hide one part (a hand, the lips, the body) and see how much the
    predicted word's probability drops. Hiding a hand is exactly what the model sees
    when MediaPipe loses that hand, so the test stays within what it was trained on.
  * Time: hide short windows of frames (they become padding, which the model ignores)
    and see which moments of the sign it relied on.
  * Agreement: what each ensemble member voted for.
Plus a downsampled skeleton of the same frames the model saw, for a replay in the app.
"""

import numpy as np

from samwaad import config
from samwaad.features import FEATURE_DIM, N_SEL, POSE_SEL, SEL, _resample, trim_idle

# Feature columns (see samwaad/features.py): pos (91*2) | hand-local (42*2) | velocity (91*2) | flags (3)
POS, LOCAL, VEL, FLAGS = 0, N_SEL * 2, N_SEL * 2 + 84, N_SEL * 4 + 84
assert FLAGS + 3 == FEATURE_DIM


def _point_cols(points):
    """Feature columns of SEL positions `points` in pos and velocity."""
    cols = []
    for i in points:
        cols += [POS + 2 * i, POS + 2 * i + 1, VEL + 2 * i, VEL + 2 * i + 1]
    return cols


_NP = len(POSE_SEL)
PARTS = {
    "right_hand": ("Right hand", _point_cols(range(_NP + 21, _NP + 42)) + list(range(LOCAL + 42, LOCAL + 84)) + [FLAGS + 1]),
    "left_hand": ("Left hand", _point_cols(range(_NP, _NP + 21)) + list(range(LOCAL, LOCAL + 42)) + [FLAGS]),
    "face": ("Lips & face", _point_cols(range(_NP + 42, N_SEL))),
    "body": ("Arms & body", _point_cols(range(_NP))),
}

# Skeleton for the replay: the points the model sees (pose subset, both hands, outer lips)
SKELETON_POINTS = POSE_SEL + list(range(33, 75)) + list(range(75, 95))


def _real_len(feat):
    return int(np.any(feat != 0, axis=1).sum())


def explain(models, feat, raw, idx_to_label):
    """feat: (MAX_LEN, FEATURE_DIM) model input; raw: (frames, 115, 3) landmarks."""
    n = _real_len(feat)
    variants = [feat]

    names = list(PARTS)
    for key in names:
        v = feat.copy()
        v[:n, PARTS[key][1]] = 0.0
        variants.append(v)

    # Sliding windows over the real frames: about 8 windows, half overlapping
    win = max(2, n // 8)
    step = max(1, win // 2)
    starts = list(range(0, max(1, n - win + 1), step))
    for s in starts:
        v = feat.copy()
        v[s: s + win] = 0.0  # all-zero rows are padding: the model skips them
        if not np.any(v):
            v[0, FLAGS + 2] = 1.0  # keep one (empty) frame so the input stays valid
        variants.append(v)

    batch = np.stack(variants)
    # Direct call, not model.predict(): predict() recompiles for every new batch size (~2.5 s)
    member_probs = [np.asarray(m(batch, training=False)) for m in models]
    probs = np.mean(member_probs, axis=0)  # (variants, classes)

    full = probs[0]
    target = int(np.argmax(full))
    base = float(full[target])

    parts = []
    for k, key in enumerate(names, start=1):
        p = probs[k]
        drop = max(0.0, base - float(p[target]))
        parts.append({
            "part": key,
            "label": PARTS[key][0],
            "drop": round(drop, 4),
            "without_it": idx_to_label[int(np.argmax(p))],
            "confidence_without_it": round(float(p[target]), 4),
        })
    total = sum(p["drop"] for p in parts) or 1.0
    for p in parts:
        p["share"] = round(p["drop"] / total, 4)
    parts.sort(key=lambda p: -p["drop"])

    # Per-frame importance: average drop of the windows covering each frame
    imp, cover = np.zeros(n), np.zeros(n)
    for j, s in enumerate(starts):
        drop = max(0.0, base - float(probs[1 + len(names) + j][target]))
        imp[s: s + win] += drop
        cover[s: s + win] += 1
    imp = imp / np.maximum(cover, 1)
    if imp.max() > 0:
        imp = imp / imp.max()

    votes = [idx_to_label[int(np.argmax(mp[0]))] for mp in member_probs]

    return {
        "word": idx_to_label[target],
        "confidence": round(base, 4),
        "parts": parts,
        "timeline": [round(float(x), 3) for x in imp],
        "agreement": {"votes": votes, "agree": sum(v == idx_to_label[target] for v in votes), "total": len(votes)},
        "skeleton": skeleton(raw, n),
    }


def skeleton(raw, n):
    """The frames the model saw (idle trimmed, resampled like the features), x/y rounded."""
    raw = trim_idle(np.asarray(raw, dtype=np.float32))
    if len(raw) > config.MAX_LEN:
        raw = _resample(raw, config.MAX_LEN)
    raw = raw[:n, SKELETON_POINTS, :2]
    frames = np.where(np.isfinite(raw), np.round(raw, 3), np.nan)
    return {
        # [frame][point] = [x, y] or null; points: 9 pose (POSE_SEL), 21 left hand, 21 right hand, 20 lips
        "frames": [[None if np.isnan(pt[0]) else [float(pt[0]), float(pt[1])] for pt in f] for f in frames],
        "layout": {"pose": len(POSE_SEL), "left_hand": 21, "right_hand": 21, "lips": 20},
    }


assert len(SEL) == N_SEL
