"""Video -> (SEQ_LEN, FEATURE_DIM) landmark sequence.

This is the only implementation. preprocess_landmarks.py and backend/main.py both
call video_to_sequence(), so training data and live input are processed the same way.
"""

import re

import cv2
import mediapipe as mp
import numpy as np

from samwaad import config

_mp_holistic = mp.solutions.holistic

_VIDEO_ID_RE = re.compile(r"^s(\d+)_t(\d+)$", re.IGNORECASE)


def normalize_label(name):
    """Folder name -> label, e.g. 'Thank you' -> 'THANKYOU'."""
    return name.replace(" ", "").upper()


def parse_video_id(video_id):
    """'S3_t2' -> (3, 2). Returns None if the name doesn't follow s<signer>_t<take>."""
    match = _VIDEO_ID_RE.match(video_id)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def canonical_video_id(video_id):
    """'S3_t2' -> 's3_t2'. Leaves other names untouched."""
    parsed = parse_video_id(video_id)
    if parsed is None:
        return video_id
    return f"s{parsed[0]}_t{parsed[1]}"


def extract_landmarks(results):
    pose = np.zeros((33, 3))
    lh = np.zeros((21, 3))
    rh = np.zeros((21, 3))

    if results.pose_landmarks:
        pose = np.array([[lm.x, lm.y, lm.z] for lm in results.pose_landmarks.landmark])

    if results.left_hand_landmarks:
        lh = np.array([[lm.x, lm.y, lm.z] for lm in results.left_hand_landmarks.landmark])

    if results.right_hand_landmarks:
        rh = np.array([[lm.x, lm.y, lm.z] for lm in results.right_hand_landmarks.landmark])

    return np.concatenate([pose, lh, rh], axis=0)  # (75, 3)


def normalize_landmarks(landmarks):
    """Centre on the mid-shoulder point and scale by shoulder width."""
    pose = landmarks[:33]

    left_shoulder = pose[11]
    right_shoulder = pose[12]

    center = (left_shoulder + right_shoulder) / 2
    shoulder_dist = np.linalg.norm(left_shoulder - right_shoulder)

    if shoulder_dist < 1e-6:
        shoulder_dist = 1.0

    return ((landmarks - center) / shoulder_dist).flatten()  # (225,)


def sample_or_pad(sequence, seq_len=config.SEQ_LEN):
    """Evenly sample seq_len frames, or pad short clips by repeating the last frame."""
    sequence = np.asarray(sequence)

    if len(sequence) == 0:
        return np.zeros((seq_len, config.FEATURE_DIM), dtype=np.float32)

    if len(sequence) >= seq_len:
        indices = np.linspace(0, len(sequence) - 1, seq_len).astype(int)
        return sequence[indices].astype(np.float32)

    pad_len = seq_len - len(sequence)
    padding = np.repeat(sequence[-1][None, :], pad_len, axis=0)
    return np.concatenate([sequence, padding], axis=0).astype(np.float32)


def video_to_sequence(video_path):
    """Read every frame in order and return (sequence, info).

    Frames are read sequentially rather than by seeking: browser-recorded webm
    files often report a bogus frame count, and seeking past the real end
    silently drops frames.
    """
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")

    # Phone videos often store a rotation flag. Whether OpenCV applies it by default
    # depends on the version/build, so set it explicitly; otherwise rotated videos
    # come out sideways and their landmarks are garbage.
    cap.set(cv2.CAP_PROP_ORIENTATION_AUTO, 1)

    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    frames = []

    try:
        with _mp_holistic.Holistic(**config.HOLISTIC_SETTINGS) as holistic:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                results = holistic.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                frames.append(normalize_landmarks(extract_landmarks(results)))
    finally:
        cap.release()

    if not frames:
        raise RuntimeError(f"No frames could be read from: {video_path}")

    frame_count = len(frames)
    # Container fps is unreliable for webm (often 1000); only trust plausible values.
    plausible_fps = fps if fps and 1 <= fps <= 240 else 0

    info = {
        "fps": plausible_fps,
        "frame_count": frame_count,
        "width": width,
        "height": height,
        "duration": frame_count / plausible_fps if plausible_fps else 0,
    }

    return sample_or_pad(frames), info


# ---------------------------------------------------------------------------
# V2: raw, variable-length landmarks (used by the Transformer pipeline)
# ---------------------------------------------------------------------------

def _points(landmarks, count):
    if landmarks is None:
        return np.full((count, 3), np.nan, dtype=np.float32)
    return np.array([[lm.x, lm.y, lm.z] for lm in landmarks.landmark], dtype=np.float32)


def frame_to_raw(results):
    """One MediaPipe result -> (RAW_POINTS, 3): pose, left hand, right hand, lips. NaN = not detected."""
    pose = _points(results.pose_landmarks, 33)
    lh = _points(results.left_hand_landmarks, 21)
    rh = _points(results.right_hand_landmarks, 21)
    if results.face_landmarks is not None:
        face_all = results.face_landmarks.landmark
        face = np.array([[face_all[i].x, face_all[i].y, face_all[i].z] for i in config.FACE_SUBSET], dtype=np.float32)
    else:
        face = np.full((len(config.FACE_SUBSET), 3), np.nan, dtype=np.float32)
    return np.concatenate([pose, lh, rh, face], axis=0)


def _resize_for_mediapipe(frame):
    h, w = frame.shape[:2]
    side = max(h, w)
    if side <= config.MAX_FRAME_SIDE:
        return frame
    s = config.MAX_FRAME_SIDE / side
    return cv2.resize(frame, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)


def video_to_raw(video_path, holistic=None):
    """Read every frame in order -> (frames, RAW_POINTS, 3) float32, NaN where not detected.

    Pass an existing `holistic` to reuse it across videos (faster for batch extraction).
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")
    cap.set(cv2.CAP_PROP_ORIENTATION_AUTO, 1)

    own = holistic is None
    if own:
        holistic = _mp_holistic.Holistic(**config.HOLISTIC_SETTINGS)

    frames = []
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame = _resize_for_mediapipe(frame)
            results = holistic.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            frames.append(frame_to_raw(results))
    finally:
        cap.release()
        if own:
            holistic.close()

    if not frames:
        raise RuntimeError(f"No frames could be read from: {video_path}")
    return np.stack(frames)
