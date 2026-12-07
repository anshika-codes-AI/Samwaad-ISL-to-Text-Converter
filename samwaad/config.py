"""Single place for paths and pipeline settings.

Every path is relative to the project root, so scripts work no matter where the
folder lives. Any path can be overridden with an environment variable, e.g.

    $env:SAMWAAD_DATASET_DIR = "D:\\new_dataset"
"""

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _path(env_name, default_relative):
    return os.path.abspath(os.environ.get(env_name, os.path.join(ROOT, default_relative)))


# =========================
# Paths
# =========================

# Raw videos. Any layout works as long as each video sits in a folder named after
# its sign label, e.g. <DATASET_DIR>/<anything>/<LABEL>/s1_t1.mp4
DATASET_DIR = _path("SAMWAAD_DATASET_DIR", "Samwaad_Dataset")

# One .npy landmark sequence per video: <LANDMARKS_DIR>/<LABEL>/<video_id>.npy
LANDMARKS_DIR = _path("SAMWAAD_LANDMARKS_DIR", "processed_landmarks")

# Train/val/test arrays (X_*.npy, y_*.npy) plus a manifest per split.
ARRAYS_DIR = _path("SAMWAAD_ARRAYS_DIR", "data_arrays")

LABEL_MAP_PATH = _path("SAMWAAD_LABEL_MAP", "label_map.json")

# The model the backend serves and evaluate.py scores by default.
MODEL_PATH = _path(
    "SAMWAAD_MODEL_PATH",
    os.path.join("models", "bilstm_attention", "best_bilstm_attention.keras"),
)

VIDEO_EXTENSIONS = (".mp4", ".avi", ".mov", ".mkv", ".webm")

# =========================
# Sequence format
# =========================

SEQ_LEN = 32
NUM_LANDMARKS = 33 + 21 + 21  # pose + left hand + right hand
FEATURE_DIM = NUM_LANDMARKS * 3  # x, y, z

# MediaPipe settings. Used for BOTH preprocessing and live inference; changing
# them means the dataset must be re-processed and the model retrained.
HOLISTIC_SETTINGS = {
    "static_image_mode": False,
    "model_complexity": 1,
    "smooth_landmarks": True,
    "enable_segmentation": False,
    "refine_face_landmarks": False,
}

# =========================
# Train / val / test split
# =========================

# Video files are named s<signer>_t<take>, e.g. s3_t2.mp4.
#
# "signer": hold out whole signers. Measures how the model does on people it has
#           never seen, which is what real users are. Use this for new models.
# "take":   the old "mixed" split. Every signer appears in training, and val/test
#           are extra takes from signers the model already knows. Kept only to
#           reproduce the old numbers.
SPLIT_MODE = os.environ.get("SAMWAAD_SPLIT_MODE", "signer")

# Used when SPLIT_MODE == "signer". Signers not listed go to training.
VAL_SIGNERS = [3]
TEST_SIGNERS = [4]

# Used when SPLIT_MODE == "take" (reproduces the old create_mixed_split.py).
TAKE_SPLIT = {
    "val": ["s3_t2"],
    "test": ["s4_t2"],
    "train": ["s1_t1", "s1_t2", "s2_t1", "s2_t2", "s3_t1", "s4_t1"],
}

# =========================
# Inference
# =========================

# Below this the backend answers PLEASE_REPEAT instead of a word. The v2 ensemble (90 words,
# label smoothing, 3 models averaged) gives lower peak confidences, so 0.5 rejected right answers.
CONFIDENCE_THRESHOLD = 0.30

MAX_UPLOAD_BYTES = 50 * 1024 * 1024

# Comma-separated list of origins allowed to call the backend.
CORS_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "SAMWAAD_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

# =========================
# V2 pipeline: new multi-signer dataset + Transformer model
# =========================

# Cleaned dataset written by tools/clean_dataset.py: <DATASET_V2_DIR>/<LABEL>/s<signer>_t<take>.mp4
DATASET_V2_DIR = _path("SAMWAAD_DATASET_V2_DIR", "Samwaad_Dataset_v2")

# Raw per-frame landmarks (variable length, NaN where a part wasn't detected):
# <LANDMARKS_V2_DIR>/<LABEL>/<video_id>.npy, shape (frames, RAW_POINTS, 3), float16
LANDMARKS_V2_DIR = _path("SAMWAAD_LANDMARKS_V2_DIR", "landmarks_v2")

# Where the Transformer and its label map / CV report are saved.
TRANSFORMER_DIR = _path("SAMWAAD_TRANSFORMER_DIR", os.path.join("models", "transformer"))

# Folder-name fixes applied when cleaning (after uppercasing and removing spaces).
LABEL_ALIASES = {"LANGAUGE": "LANGUAGE"}

# Landmarks stored per frame: 33 pose + 21 left hand + 21 right hand + face subset.
# Lips carry meaning in ISL (mouthing, expressions), so we keep the 40 lip points.
FACE_SUBSET = [
    61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 146, 91, 181, 84, 17, 314, 405, 321, 375,
    78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308,
]
RAW_POINTS = 33 + 21 + 21 + len(FACE_SUBSET)  # 115

# Frames longer than this are resampled; shorter ones are padded and masked.
MAX_LEN = 64

# Downscale frames before MediaPipe (faster; landmarks are resolution-independent).
# Applied identically during extraction and live inference.
MAX_FRAME_SIDE = 960

# The original 32x225 BiLSTM (used by the v1 scripts such as evaluate.py).
LEGACY_MODEL_PATH = os.path.join(ROOT, "models", "bilstm_attention", "best_bilstm_attention.keras")

# Serve the Transformer automatically once it has been trained, unless overridden.
_TRANSFORMER_MODEL = os.path.join(TRANSFORMER_DIR, "samwaad_transformer.keras")
if "SAMWAAD_MODEL_PATH" not in os.environ and os.path.exists(_TRANSFORMER_MODEL):
    MODEL_PATH = _TRANSFORMER_MODEL
