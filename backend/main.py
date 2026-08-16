import os
import json
import shutil
import cv2
import numpy as np
import tensorflow as tf
import mediapipe as mp

from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from tensorflow.keras.layers import Layer

from datetime import datetime
# =========================
# Paths
# =========================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MODEL_PATH = os.path.join(
    BASE_DIR,
    "models",
    "bilstm_attention",
    "best_bilstm_attention.keras"
)

LABEL_MAP_PATH = os.path.join(BASE_DIR, "label_map.json")

TEMP_DIR = os.path.join(BASE_DIR, "backend", "temp_videos")
os.makedirs(TEMP_DIR, exist_ok=True)

SEQ_LEN = 32
FEATURE_DIM = 225
CONFIDENCE_THRESHOLD = 0.50


# =========================
# Attention Layer
# =========================

class AttentionLayer(Layer):
    def build(self, input_shape):
        self.W = self.add_weight(
            name="attention_weight",
            shape=(input_shape[-1], 1),
            initializer="glorot_uniform",
            trainable=True
        )
        self.b = self.add_weight(
            name="attention_bias",
            shape=(input_shape[1], 1),
            initializer="zeros",
            trainable=True
        )

    def call(self, inputs):
        score = tf.keras.backend.tanh(
            tf.keras.backend.dot(inputs, self.W) + self.b
        )
        weights = tf.keras.backend.softmax(score, axis=1)
        context = inputs * weights
        return tf.keras.backend.sum(context, axis=1)


# =========================
# Load Model and Labels
# =========================

print("Loading model...")

model = tf.keras.models.load_model(
    MODEL_PATH,
    custom_objects={"AttentionLayer": AttentionLayer}
)

with open(LABEL_MAP_PATH, "r") as f:
    label_map = json.load(f)

idx_to_label = {v: k for k, v in label_map.items()}

print("Model loaded successfully.")
print("Classes:", len(idx_to_label))


# =========================
# FastAPI App
# =========================

app = FastAPI(title="Samwaad ISL Recognition Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================
# MediaPipe Setup
# =========================

mp_holistic = mp.solutions.holistic


def extract_landmarks(results):
    pose = np.zeros((33, 3))
    lh = np.zeros((21, 3))
    rh = np.zeros((21, 3))

    if results.pose_landmarks:
        pose = np.array([
            [lm.x, lm.y, lm.z]
            for lm in results.pose_landmarks.landmark
        ])

    if results.left_hand_landmarks:
        lh = np.array([
            [lm.x, lm.y, lm.z]
            for lm in results.left_hand_landmarks.landmark
        ])

    if results.right_hand_landmarks:
        rh = np.array([
            [lm.x, lm.y, lm.z]
            for lm in results.right_hand_landmarks.landmark
        ])

    landmarks = np.concatenate([pose, lh, rh], axis=0)
    return landmarks


def normalize_landmarks(landmarks):
    pose = landmarks[:33]

    left_shoulder = pose[11]
    right_shoulder = pose[12]

    center = (left_shoulder + right_shoulder) / 2
    shoulder_dist = np.linalg.norm(left_shoulder - right_shoulder)

    if shoulder_dist < 1e-6:
        shoulder_dist = 1.0

    normalized = (landmarks - center) / shoulder_dist
    return normalized.flatten()


def sample_or_pad(sequence):
    sequence = np.array(sequence)

    if len(sequence) == 0:
        return np.zeros((SEQ_LEN, FEATURE_DIM), dtype=np.float32)

    if len(sequence) >= SEQ_LEN:
        indices = np.linspace(0, len(sequence) - 1, SEQ_LEN).astype(int)
        sequence = sequence[indices]
    else:
        pad_len = SEQ_LEN - len(sequence)
        padding = np.repeat(sequence[-1][None, :], pad_len, axis=0)
        sequence = np.concatenate([sequence, padding], axis=0)

    return sequence.astype(np.float32)

def preprocess_video(video_path):
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise RuntimeError("Could not open video")

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if total_frames <= 0:
        cap.release()
        raise RuntimeError("Could not determine video frame count")

    # We only need SEQ_LEN frames for the model
    num_frames = min(total_frames, SEQ_LEN)

    frame_indices = np.linspace(
        0,
        total_frames - 1,
        num_frames
    ).astype(int)

    sequence = []

    with mp_holistic.Holistic(
        static_image_mode=False,
        model_complexity=0,
        smooth_landmarks=False,
        enable_segmentation=False,
        refine_face_landmarks=False
    ) as holistic:

        for frame_idx in frame_indices:

            cap.set(cv2.CAP_PROP_POS_FRAMES, int(frame_idx))

            ret, frame = cap.read()

            if not ret:
                continue

            frame_rgb = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            results = holistic.process(frame_rgb)

            landmarks = extract_landmarks(results)
            landmarks = normalize_landmarks(landmarks)

            sequence.append(landmarks)

    cap.release()

    final_sequence = sample_or_pad(sequence)

    return final_sequence.astype(np.float32)

def predict_from_sequence(sequence):
    input_data = np.expand_dims(sequence, axis=0)

    probs = model.predict(input_data, verbose=0)[0]

    top3_indices = np.argsort(probs)[-3:][::-1]

    top3 = []

    for idx in top3_indices:
        top3.append({
            "label": idx_to_label[int(idx)],
            "confidence": float(probs[idx])
        })

    best = top3[0]

    final_prediction = best["label"]

    if best["confidence"] < CONFIDENCE_THRESHOLD:
        final_prediction = "PLEASE_REPEAT"

    return {
        "prediction": final_prediction,
        "raw_prediction": best["label"],
        "confidence": best["confidence"],
        "top3": top3
    }


# =========================
# Routes
# =========================

@app.get("/")
def home():
    return {
        "message": "Samwaad ISL Backend is running",
        "model": "BiLSTM + Attention",
        "classes": len(idx_to_label)
    }


@app.post("/predict-video")
async def predict_video(file: UploadFile = File(...)):
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        file_path = os.path.join(TEMP_DIR, f"recording_{timestamp}.webm")

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        print("Saved video at:", file_path)
        print("Exists after save:", os.path.exists(file_path))
        print("File size:", os.path.getsize(file_path))
        sequence = preprocess_video(file_path)

        if sequence.shape != (SEQ_LEN, FEATURE_DIM):
            return {
                "status": "error",
                "message": f"Invalid sequence shape: {sequence.shape}"
            }

        result = predict_from_sequence(sequence)

        # os.remove(file_path)

        return {
            "status": "success",
            **result
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }