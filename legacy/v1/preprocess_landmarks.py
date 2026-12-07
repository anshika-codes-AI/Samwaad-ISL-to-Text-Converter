"""Step 1: raw videos -> one landmark .npy per video.

Finds every video under DATASET_DIR (any folder depth). The label is the name of
the folder the video sits in. Output: <LANDMARKS_DIR>/<LABEL>/<video_id>.npy and
<LANDMARKS_DIR>/metadata.csv.

    python -m legacy.v1.preprocess_landmarks            # skips videos already processed
    python -m legacy.v1.preprocess_landmarks --force    # re-process everything
"""

import argparse
import os
from collections import defaultdict

import numpy as np
import pandas as pd
from tqdm import tqdm

from samwaad import config
from samwaad.landmarks import (
    canonical_video_id,
    normalize_label,
    parse_video_id,
    video_to_sequence,
)


def find_videos(dataset_dir):
    videos = []
    for folder, _, files in os.walk(dataset_dir):
        for name in sorted(files):
            if name.lower().endswith(config.VIDEO_EXTENSIONS):
                videos.append(os.path.join(folder, name))
    return sorted(videos)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force", action="store_true", help="re-process videos that already have a .npy")
    args = parser.parse_args()

    if not os.path.isdir(config.DATASET_DIR):
        raise SystemExit(f"Dataset folder not found: {config.DATASET_DIR}")

    videos = find_videos(config.DATASET_DIR)
    print(f"Found {len(videos)} videos in {config.DATASET_DIR}")

    # Two videos with the same label and id would overwrite each other's .npy.
    seen = defaultdict(list)
    for path in videos:
        label = normalize_label(os.path.basename(os.path.dirname(path)))
        video_id = canonical_video_id(os.path.splitext(os.path.basename(path))[0])
        seen[(label, video_id)].append(path)

    duplicates = {key: paths for key, paths in seen.items() if len(paths) > 1}
    if duplicates:
        for (label, video_id), paths in duplicates.items():
            print(f"Duplicate {label}/{video_id}:")
            for p in paths:
                print("   ", p)
        raise SystemExit("Rename the duplicate videos so each label/video id is unique.")

    metadata = []

    for (label, video_id), (path,) in tqdm(sorted(seen.items()), desc="Videos"):
        output_path = os.path.join(config.LANDMARKS_DIR, label, video_id + ".npy")
        parsed = parse_video_id(video_id)
        row = {
            "video_id": video_id,
            "label": label,
            "signer": parsed[0] if parsed else "",
            "take": parsed[1] if parsed else "",
            "original_path": os.path.relpath(path, config.ROOT),
            "landmark_path": os.path.relpath(output_path, config.ROOT),
        }

        if os.path.exists(output_path) and not args.force:
            metadata.append({**row, "status": "skipped (already processed)"})
            continue

        try:
            sequence, info = video_to_sequence(path)
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            np.save(output_path, sequence)
            metadata.append({**row, **info, "status": "success"})
        except Exception as e:
            metadata.append({**row, "status": f"failed: {e}"})

    os.makedirs(config.LANDMARKS_DIR, exist_ok=True)
    metadata_path = os.path.join(config.LANDMARKS_DIR, "metadata.csv")
    df = pd.DataFrame(metadata)
    df.to_csv(metadata_path, index=False)

    print("\nStatus counts:")
    print(df["status"].str.split(":").str[0].value_counts().to_string())

    unnamed = df[df["signer"] == ""]
    if len(unnamed):
        print(f"\nWarning: {len(unnamed)} videos are not named s<signer>_t<take> "
              "and will be skipped by prepare_data.py, e.g.", unnamed["original_path"].iloc[0])

    print("\nLandmarks:", config.LANDMARKS_DIR)
    print("Metadata: ", metadata_path)


if __name__ == "__main__":
    main()
