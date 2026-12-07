"""Step 2: landmark .npy files -> train/val/test arrays.

Reads every .npy under LANDMARKS_DIR (the label is its folder name), assigns each
to a split by signer (see SPLIT_MODE in samwaad/config.py), checks the data, and
writes to ARRAYS_DIR:

    X_<split>.npy, y_<split>.npy, <split>_manifest.csv   (manifest rows match X order)

    python -m legacy.v1.prepare_data                     # uses SPLIT_MODE from config (default: signer)
    python -m legacy.v1.prepare_data --split-mode take   # old "mixed" split, to reproduce old numbers
    python -m legacy.v1.prepare_data --rebuild-label-map # new label set, e.g. a new dataset
"""

import argparse
import json
import os
from collections import defaultdict

import numpy as np
import pandas as pd

from samwaad import config
from samwaad.landmarks import canonical_video_id, normalize_label, parse_video_id

SPLITS = ["train", "val", "test"]


def collect_files(landmarks_dir):
    rows = []
    for folder, _, files in os.walk(landmarks_dir):
        for name in files:
            if not name.endswith(".npy"):
                continue
            path = os.path.join(folder, name)
            video_id = canonical_video_id(os.path.splitext(name)[0])
            parsed = parse_video_id(video_id)
            rows.append({
                "path": path,
                "label": normalize_label(os.path.basename(folder)),
                "video_id": video_id,
                "signer": parsed[0] if parsed else None,
                "take": parsed[1] if parsed else None,
            })
    return rows


def assign_split(row, mode):
    if mode == "signer":
        if row["signer"] in config.TEST_SIGNERS:
            return "test"
        if row["signer"] in config.VAL_SIGNERS:
            return "val"
        return "train"

    if mode == "take":
        for split, ids in config.TAKE_SPLIT.items():
            if row["video_id"] in ids:
                return split
        return None

    raise SystemExit(f"Unknown split mode: {mode}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split-mode", default=config.SPLIT_MODE, choices=["signer", "take"])
    parser.add_argument("--rebuild-label-map", action="store_true",
                        help="write label_map.json from the labels found (alphabetical)")
    args = parser.parse_args()

    rows = collect_files(config.LANDMARKS_DIR)
    if not rows:
        raise SystemExit(f"No .npy files found in {config.LANDMARKS_DIR}. Run preprocess_landmarks.py first.")

    unnamed = [r for r in rows if r["signer"] is None]
    if unnamed:
        print(f"Skipping {len(unnamed)} files not named s<signer>_t<take>, e.g. {unnamed[0]['path']}")
    rows = [r for r in rows if r["signer"] is not None]

    # The same video found twice (e.g. old and new folder layouts side by side).
    by_key = defaultdict(list)
    for r in rows:
        by_key[(r["label"], r["video_id"])].append(r["path"])
    duplicates = {k: v for k, v in by_key.items() if len(v) > 1}
    if duplicates:
        (label, vid), paths = next(iter(duplicates.items()))
        raise SystemExit(f"{len(duplicates)} label/video ids appear more than once, e.g. {label}/{vid}:\n  "
                         + "\n  ".join(paths))

    # ---- Label map
    labels_found = sorted({r["label"] for r in rows})
    if args.rebuild_label_map or not os.path.exists(config.LABEL_MAP_PATH):
        label_map = {label: i for i, label in enumerate(labels_found)}
        with open(config.LABEL_MAP_PATH, "w") as f:
            json.dump(label_map, f, indent=4)
        print(f"Wrote {config.LABEL_MAP_PATH} ({len(label_map)} labels)")
    else:
        with open(config.LABEL_MAP_PATH) as f:
            label_map = json.load(f)
        unknown = sorted(set(labels_found) - set(label_map))
        if unknown:
            raise SystemExit(f"Labels not in label_map.json: {unknown}\n"
                             "Run with --rebuild-label-map (then retrain) to include them.")

    # ---- Assign splits
    for r in rows:
        r["split"] = assign_split(r, args.split_mode)
    skipped = [r for r in rows if r["split"] is None]
    if skipped:
        print(f"Split '{args.split_mode}' has no place for {len(skipped)} files, e.g. {skipped[0]['path']}")
    rows = [r for r in rows if r["split"] is not None]

    # ---- Build arrays with checks
    expected_shape = (config.SEQ_LEN, config.FEATURE_DIM)
    os.makedirs(config.ARRAYS_DIR, exist_ok=True)
    problems = 0

    print(f"\nSplit mode: {args.split_mode}")
    for split in SPLITS:
        split_rows = sorted((r for r in rows if r["split"] == split),
                            key=lambda r: (r["label"], r["video_id"]))
        X, y, kept = [], [], []

        for r in split_rows:
            data = np.load(r["path"])
            if data.shape != expected_shape:
                print(f"  Bad shape {data.shape}: {r['path']}")
                problems += 1
                continue
            if not np.isfinite(data).all():
                print(f"  NaN/inf values: {r['path']}")
                problems += 1
                continue
            X.append(data)
            y.append(label_map[r["label"]])
            kept.append(r)

        X = np.array(X, dtype=np.float32).reshape(-1, *expected_shape)
        y = np.array(y, dtype=np.int32)

        np.save(os.path.join(config.ARRAYS_DIR, f"X_{split}.npy"), X)
        np.save(os.path.join(config.ARRAYS_DIR, f"y_{split}.npy"), y)
        manifest = pd.DataFrame(kept, columns=["label", "video_id", "signer", "take", "path"])
        manifest.to_csv(os.path.join(config.ARRAYS_DIR, f"{split}_manifest.csv"), index=False)

        signers = sorted({r["signer"] for r in kept})
        missing = sorted(set(label_map) - {r["label"] for r in kept})
        print(f"  {split:5s} {len(X):5d} samples | signers {signers} | "
              f"{len(label_map) - len(missing)}/{len(label_map)} labels")
        if missing and split != "train":
            print(f"        labels with no {split} samples: {missing[:10]}{' ...' if len(missing) > 10 else ''}")
        if missing and split == "train":
            print(f"  WARNING: labels with no training samples: {missing}")

    if args.split_mode == "signer":
        overlap = set(config.VAL_SIGNERS) & set(config.TEST_SIGNERS)
        if overlap:
            print(f"WARNING: signers {sorted(overlap)} are in both VAL_SIGNERS and TEST_SIGNERS")

    print(f"\n{problems} files skipped for bad shape or values.")
    print("Arrays saved in:", config.ARRAYS_DIR)


if __name__ == "__main__":
    main()
