"""Clean + extract in one pass, straight from the raw dataset folder (e.g. Google Drive in Colab).

Made for running on Colab so nothing has to be downloaded to a laptop:
  * the raw dataset is only READ (never written, moved or deleted)
  * duplicate videos are found by content hash and processed once; every copy is still used for
    training: it gets its own landmark file (a copy) and _groups.csv records which files share
    content, so evaluation never tests on a video whose copy was in training
  * folder names are normalised (spaces, case, LANGAUGE -> LANGUAGE) and signer numbers
    taken from the s<N>_t<NN> file names, exactly like tools/clean_dataset.py
  * landmarks go to --out as <LABEL>/s<signer>_t<take>.npy (small; about 50 KB per clip)
  * fully resumable: hashes are cached and finished clips skipped, so if Colab disconnects,
    just run it again

    python extract_from_drive.py --src "/content/drive/MyDrive/Samwaad_Dataset" \
                                 --out "/content/drive/MyDrive/samwaad_work/landmarks_v2"
    python extract_from_drive.py ... --limit 30       # trial run
    python extract_from_drive.py ... --shard 1/2      # split the work over two Colab sessions
                                                      # (the other one runs --shard 2/2)
"""

import argparse
import csv
import hashlib
import json
import os
import shutil
import time
from collections import Counter, defaultdict
from multiprocessing import Pool

import numpy as np

from tools.clean_dataset import VIDEO_RE, normalize_label

CHUNK = 1 << 20


def quick_hash(path, size):
    """Fingerprint of size + first and last MB. Reading whole videos over Google Drive is slow;
    re-uploads of the same file still match exactly, and different recordings never do."""
    h = hashlib.sha1(str(size).encode())
    with open(path, "rb") as f:
        h.update(f.read(CHUNK))
        if size > 2 * CHUNK:
            f.seek(-CHUNK, os.SEEK_END)
        h.update(f.read(CHUNK))
    return h.hexdigest()


VIDEO_EXTS = (".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".3gp")


def is_video(path):
    """By extension, or by content for files uploaded without one (e.g. 's5_t03s5_t03s5_t3')."""
    if path.lower().endswith(VIDEO_EXTS):
        return True
    if os.path.splitext(path)[1] and not os.path.splitext(path)[1][1:].isdigit():
        return False  # some other known type (.jpg, .txt, ...)
    try:
        with open(path, "rb") as f:
            head = f.read(12)
    except OSError:
        return False
    return head[4:8] == b"ftyp" or head[:4] == bytes.fromhex("1a45dfa3") or head[:4] == b"RIFF"


def _save_json(obj, path):
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f)
    os.replace(tmp, path)


def _extract(job):
    from samwaad.landmarks import video_to_raw  # loaded once per worker process

    src, out = job
    t0 = time.time()
    try:
        raw = video_to_raw(src)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        tmp = out + ".tmp.npy"
        np.save(tmp, raw.astype(np.float16))
        os.replace(tmp, out)
        hands = float(np.isfinite(raw[:, 33:75, 0]).any(axis=1).mean())
        return src, out, len(raw), hands, time.time() - t0, "ok"
    except Exception as e:
        return src, out, 0, 0.0, time.time() - t0, f"failed: {e}"


def build_plan(src, cache_path):
    """List every video, assign signer numbers and output names, drop duplicates. Deterministic."""
    cache = {}
    if os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as f:
            cache = json.load(f)

    signer_dirs = sorted(d for d in os.listdir(src) if os.path.isdir(os.path.join(src, d)))
    files, signer_ids, used = [], {}, set()
    for sdir in signer_dirs:
        ids = Counter()
        for root, _, names in os.walk(os.path.join(src, sdir)):
            for name in sorted(names):
                if not is_video(os.path.join(root, name)):
                    continue
                m = VIDEO_RE.match(os.path.splitext(name)[0])
                if m:
                    ids[int(m.group(1))] += 1
                files.append((sdir, normalize_label(os.path.basename(root)), os.path.join(root, name),
                              int(m.group(2)) if m else None))
        if ids:
            sid = ids.most_common(1)[0][0]
            if sid in used:
                raise SystemExit(f"Signer number s{sid} is used by two folders ({sdir!r} and another).")
            signer_ids[sdir] = sid
            used.add(sid)
    for sdir in signer_dirs:
        if sdir not in signer_ids:
            signer_ids[sdir] = max(used | {0}) + 1
            used.add(signer_ids[sdir])

    files.sort(key=lambda p: (signer_ids[p[0]], p[1], p[3] if p[3] is not None else 10**6, p[2]))
    print(f"{len(files)} video files from {len(signer_dirs)} signers; hashing (cached after the first run)...")

    seen, taken, plan, dups = {}, defaultdict(set), [], []
    t0 = time.time()
    for i, (sdir, label, path, take) in enumerate(files, 1):
        st = os.stat(path)
        key = f"{os.path.relpath(path, src)}|{st.st_size}|{int(st.st_mtime)}"
        digest = cache.get(key) or quick_hash(path, st.st_size)
        cache[key] = digest
        if i % 200 == 0:
            print(f"  hashed {i}/{len(files)} ({time.time() - t0:.0f}s)", flush=True)
            _save_json(cache, cache_path)
        if digest in seen:
            dups.append((path, seen[digest], signer_ids[sdir], label))
            continue
        sid = signer_ids[sdir]
        new_take = take
        if new_take is None or new_take in taken[(label, sid)]:
            new_take = max(taken[(label, sid)] | {0}) + 1
        taken[(label, sid)].add(new_take)
        name = f"{label}/s{sid}_t{new_take:02d}"
        seen[digest] = name
        plan.append((path, name, sid, label))

    _save_json(cache, cache_path)

    # Duplicates get names after all originals, so originals keep the names they always had.
    copies = []
    for path, original, sid, label in dups:
        new_take = max(taken[(label, sid)] | {0}) + 1
        taken[(label, sid)].add(new_take)
        copies.append((path, f"{label}/s{sid}_t{new_take:02d}", sid, label, original))
    return plan, copies, signer_ids


def write_copies(copies, out):
    """Give each duplicate video its own landmark file, copied from its original's."""
    made = waiting = 0
    for _, name, _, _, original in copies:
        dst, srcf = os.path.join(out, name + ".npy"), os.path.join(out, original + ".npy")
        if os.path.exists(dst):
            continue
        if not os.path.exists(srcf):
            waiting += 1
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(srcf, dst + ".tmp.npy")
        os.replace(dst + ".tmp.npy", dst)
        made += 1
    return made, waiting


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--src", required=True, help="raw dataset folder: <signer>/<word>/s<N>_t<NN>.mp4 (read-only)")
    p.add_argument("--out", required=True, help="where to write landmarks (e.g. a folder in your Drive)")
    p.add_argument("--workers", type=int, default=max(1, os.cpu_count() or 1))
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--shard", default="1/1", help="K/N: process only every N-th clip, starting at K")
    args = p.parse_args()

    src, out = os.path.abspath(args.src), os.path.abspath(args.out)
    if not os.path.isdir(src):
        raise SystemExit(f"Dataset folder not found: {src}")
    if os.path.commonpath([src, out]) == src:
        raise SystemExit("--out must be outside --src (the dataset folder is never written to)")
    os.makedirs(out, exist_ok=True)

    plan, copies, signer_ids = build_plan(src, os.path.join(out, "_hash_cache.json"))

    # Reports (written next to the landmarks, never into the dataset)
    counts = defaultdict(Counter)
    for _, name, sid, label in plan:
        counts[sid][label] += 1
    for _, name, sid, label, _ in copies:
        counts[sid][label] += 1
    sids = sorted(counts)
    labels = sorted({l for c in counts.values() for l in c})
    with open(os.path.join(out, "_counts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label"] + [f"s{s}" for s in sids] + ["total"])
        for l in labels:
            row = [counts[s][l] for s in sids]
            w.writerow([l] + row + [sum(row)])
    with open(os.path.join(out, "_duplicates.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["duplicate video", "saved as", "same content as"])
        w.writerows((os.path.relpath(a, src), name, original) for a, name, _, _, original in copies)
    # Which landmark files share content (training keeps them on the same side of every split)
    with open(os.path.join(out, "_groups.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "group", "video"])
        w.writerows((name, name, os.path.relpath(path, src)) for path, name, _, _ in plan)
        w.writerows((name, original, os.path.relpath(path, src)) for path, name, _, _, original in copies)

    cross = sum(1 for _, _, _, label, original in copies if original.split("/")[0] != label)
    print("\nSigners:")
    for sdir, sid in sorted(signer_ids.items(), key=lambda kv: kv[1]):
        print(f"  s{sid:<2} {sdir.strip():<22} {sum(counts[sid].values()):5d} videos")
    print(f"Labels: {len(labels)} | videos used: {len(plan) + len(copies)} "
          f"({len(plan)} unique recordings + {len(copies)} duplicate copies, all kept)")
    if cross:
        print(f"WARNING: {cross} videos have the same content as a video of a DIFFERENT word "
              f"(see _duplicates.csv); they are kept, under their own folder's word")

    jobs = [(path, os.path.join(out, name + ".npy")) for path, name, _, _ in plan]
    k, n = (int(x) for x in args.shard.split("/"))
    if not 1 <= k <= n:
        raise SystemExit("--shard must look like 1/2")
    jobs = jobs[k - 1::n]
    todo = [j for j in jobs if not os.path.exists(j[1])]
    done = len(jobs) - len(todo)
    if args.limit:
        todo = todo[: args.limit]
    print(f"\n{done} already extracted, {len(todo)} to process now"
          f"{f' (trial limit; {len(jobs) - done} left in total)' if args.limit else ''}, {args.workers} workers")
    if not todo:
        made, waiting = write_copies(copies, out)
        print(f"Duplicate copies: {made} written now, {waiting} waiting for their original")
        return

    rows, t0 = [], time.time()
    with Pool(args.workers) as pool:
        for i, row in enumerate(pool.imap_unordered(_extract, todo), 1):
            rows.append(row)
            if i % 20 == 0 or i == len(todo):
                rate = (time.time() - t0) / i
                fails = sum(r[5] != "ok" for r in rows)
                print(f"  {i}/{len(todo)}  {rate:.1f}s/clip  ~{rate * (len(todo) - i) / 60:.0f} min left  failures: {fails}",
                      flush=True)

    report = os.path.join(out, "_extraction_report.csv" if n == 1 else f"_extraction_report_{k}of{n}.csv")
    new = not os.path.exists(report)
    with open(report, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["video", "saved as", "frames", "hand_detected_ratio", "seconds", "status"])
        for s, o, n, hands, secs, status in rows:
            w.writerow([os.path.relpath(s, src), os.path.relpath(o, out), n, f"{hands:.2f}", f"{secs:.1f}", status])
    made, waiting = write_copies(copies, out)
    print(f"\nDone in {(time.time() - t0) / 60:.1f} min. Failures: {sum(r[5] != 'ok' for r in rows)}. Report: {report}")
    print(f"Duplicate copies: {made} written now, {waiting} waiting for their original"
          + (" (run again once the other shard finishes)" if waiting else ""))


if __name__ == "__main__":
    main()
