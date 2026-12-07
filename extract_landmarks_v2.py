"""Step 1 (v2): cleaned videos -> raw landmark sequences, using several CPU cores.

Reads <DATASET_V2_DIR>/<LABEL>/<video_id>.mp4 and writes
<LANDMARKS_V2_DIR>/<LABEL>/<video_id>.npy with shape (frames, 115, 3), float16,
NaN where a body part wasn't detected. Already-extracted videos are skipped, so you
can stop it any time and run it again to continue.

    python extract_landmarks_v2.py                 # uses (CPU cores - 1) workers
    python extract_landmarks_v2.py --workers 4
    python extract_landmarks_v2.py --limit 50      # quick trial on the first 50 videos
"""

import argparse
import csv
import os
import time
from multiprocessing import Pool

import numpy as np


def _rel(path, start):
    """Relative path when possible (different drives on Windows can't be relative)."""
    try:
        return os.path.relpath(path, start)
    except ValueError:
        return path


def _work(job):
    # Imported inside the worker so each process loads MediaPipe once.
    from samwaad.landmarks import video_to_raw

    src, out = job
    t0 = time.time()
    try:
        raw = video_to_raw(src)  # fresh tracker per video: no state leaks between clips
        os.makedirs(os.path.dirname(out), exist_ok=True)
        tmp = out + ".tmp.npy"
        np.save(tmp, raw.astype(np.float16))
        os.replace(tmp, out)  # atomic: a half-written file never looks finished
        hands = np.isfinite(raw[:, 33:75, 0]).any(axis=1).mean()
        return src, out, len(raw), float(hands), time.time() - t0, "ok"
    except Exception as e:  # keep going; failures are listed in the report
        return src, out, 0, 0.0, time.time() - t0, f"failed: {e}"


def main():
    from samwaad import config

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    parser.add_argument("--limit", type=int, default=0, help="only process this many videos (for a trial run)")
    args = parser.parse_args()

    src_root, out_root = config.DATASET_V2_DIR, config.LANDMARKS_V2_DIR
    if not os.path.isdir(src_root):
        raise SystemExit(f"Clean dataset not found: {src_root}\nRun tools/clean_dataset.py first.")

    jobs, skipped = [], 0
    for label in sorted(os.listdir(src_root)):
        folder = os.path.join(src_root, label)
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if not name.lower().endswith(config.VIDEO_EXTENSIONS):
                continue
            out = os.path.join(out_root, label, os.path.splitext(name)[0] + ".npy")
            if os.path.exists(out):
                skipped += 1
            else:
                jobs.append((os.path.join(folder, name), out))
    if args.limit:
        jobs = jobs[: args.limit]

    print(f"{len(jobs)} videos to process, {skipped} already done, {args.workers} workers")
    if not jobs:
        return

    rows, t0 = [], time.time()
    with Pool(args.workers) as pool:
        for i, row in enumerate(pool.imap_unordered(_work, jobs), 1):
            rows.append(row)
            if i % 20 == 0 or i == len(jobs):
                rate = (time.time() - t0) / i
                eta = rate * (len(jobs) - i) / 60
                fails = sum(r[5] != "ok" for r in rows)
                print(f"  {i}/{len(jobs)}  {rate:.1f}s/video  ~{eta:.0f} min left  failures: {fails}", flush=True)

    os.makedirs(out_root, exist_ok=True)
    report = os.path.join(out_root, "extraction_report.csv")
    new = not os.path.exists(report)
    with open(report, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["video", "frames", "hand_detected_ratio", "seconds", "status"])
        for src, out, n, hands, secs, status in rows:
            w.writerow([_rel(src, config.ROOT), n, f"{hands:.2f}", f"{secs:.1f}", status])

    bad = [r for r in rows if r[5] != "ok"]
    weak = [r for r in rows if r[5] == "ok" and r[3] < 0.3]
    print(f"\nDone in {(time.time() - t0) / 60:.1f} min. Failures: {len(bad)}. "
          f"Clips with hands found in <30% of frames: {len(weak)} (check lighting / framing).")
    print("Report:", report)


if __name__ == "__main__":
    main()
