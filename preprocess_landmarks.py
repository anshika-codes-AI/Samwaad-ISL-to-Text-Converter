import os
import cv2
import numpy as np
import pandas as pd
from tqdm import tqdm
import mediapipe as mp

DATASET_DIR = "Samwaad_Dataset"
OUTPUT_DIR = "processed_landmarks"
SEQ_LEN = 32

mp_holistic = mp.solutions.holistic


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

    landmarks = np.concatenate([pose, lh, rh], axis=0)  # 75 x 3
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
    return normalized.flatten()  # 225 features


def sample_or_pad(sequence, seq_len=32):
    sequence = np.array(sequence)

    if len(sequence) == 0:
        return np.zeros((seq_len, 225))

    if len(sequence) >= seq_len:
        indices = np.linspace(0, len(sequence) - 1, seq_len).astype(int)
        return sequence[indices]

    pad_len = seq_len - len(sequence)
    padding = np.repeat(sequence[-1][None, :], pad_len, axis=0)
    return np.concatenate([sequence, padding], axis=0)


def process_video(video_path):
    cap = cv2.VideoCapture(video_path)

    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    duration = frame_count / fps if fps and fps > 0 else 0

    sequence = []

    with mp_holistic.Holistic(
        static_image_mode=False,
        model_complexity=1,
        smooth_landmarks=True,
        enable_segmentation=False,
        refine_face_landmarks=False
    ) as holistic:

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = holistic.process(frame_rgb)

            landmarks = extract_landmarks(results)
            landmarks = normalize_landmarks(landmarks)
            sequence.append(landmarks)

    cap.release()

    final_sequence = sample_or_pad(sequence, SEQ_LEN)

    return final_sequence, {
        "fps": fps,
        "frame_count": frame_count,
        "width": width,
        "height": height,
        "duration": duration
    }


def main():
    metadata = []

    for split in ["train","val", "test"]:
        split_path = os.path.join(DATASET_DIR, split)

        for label in sorted(os.listdir(split_path)):
            label_path = os.path.join(split_path, label)

            if not os.path.isdir(label_path):
                continue

            output_label_dir = os.path.join(OUTPUT_DIR, split, label)
            os.makedirs(output_label_dir, exist_ok=True)

            videos = [v for v in os.listdir(label_path) if v.lower().endswith((".mp4", ".avi", ".mov", ".mkv"))]

            for video in tqdm(videos, desc=f"{split}/{label}"):
                video_path = os.path.join(label_path, video)

                try:
                    data, info = process_video(video_path)

                    output_name = os.path.splitext(video)[0] + ".npy"
                    output_path = os.path.join(output_label_dir, output_name)

                    np.save(output_path, data)

                    metadata.append({
                        "video_id": os.path.splitext(video)[0],
                        "label": label,
                        "split": split,
                        "original_path": video_path,
                        "landmark_path": output_path,
                        "shape": str(data.shape),
                        **info,
                        "status": "success"
                    })

                except Exception as e:
                    metadata.append({
                        "video_id": os.path.splitext(video)[0],
                        "label": label,
                        "split": split,
                        "original_path": video_path,
                        "landmark_path": "",
                        "shape": "",
                        "fps": "",
                        "frame_count": "",
                        "width": "",
                        "height": "",
                        "duration": "",
                        "status": f"failed: {e}"
                    })

    df = pd.DataFrame(metadata)
    df.to_csv("metadata.csv", index=False)

    print("\nPreprocessing complete.")
    print("Saved landmarks to:", OUTPUT_DIR)
    print("Saved metadata.csv")


if __name__ == "__main__":
    main()