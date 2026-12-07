"""Step 0: clean the raw multi-signer dataset downloaded from Google Drive.

Input layout (as on Drive):   <src>/<SIGNER NAME>/<WORD>/s<N>_t<NN>.mp4
Output layout:                <dst>/<LABEL>/s<N>_t<NN>.mp4

What it fixes:
  * exact duplicate videos (same bytes under different names or folders) -> kept once
  * folder names with stray spaces / case / known misspellings (see LABEL_ALIASES)
  * Drive's " (1)" copies and name clashes -> renamed to the next free take number
  * a signer whose files carry no s<N> prefix -> given its own signer number

It never modifies <src>. Reports go to reports/dataset_v2_*.csv.

    python tools/clean_dataset.py --src "D:/Downloads/Samwaad_Dataset"
    python tools/clean_dataset.py --src ... --link      # hard-link instead of copy (same drive only)
"""

import argparse
import csv
import hashlib
import os
import re
import shutil
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from samwaad import config  # noqa: E402

VIDEO_RE = re.compile(r"^s(\d+)_t(\d+)", re.IGNORECASE)


def _rel(path, start):
    try:
        return os.path.relpath(path, start)
    except ValueError:  # different drives on Windows
        return path


def normalize_label(name):
    label = re.sub(r"\s+", "", name).upper()
    return config.LABEL_ALIASES.get(label, label)


def file_hash(path, chunk=1 << 20):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--src", required=True, help="raw dataset folder (one sub-folder per signer)")
    parser.add_argument("--dst", default=config.DATASET_V2_DIR)
    parser.add_argument("--link", action="store_true", help="hard-link files instead of copying")
    args = parser.parse_args()

    src = os.path.abspath(args.src)
    dst = os.path.abspath(args.dst)
    if not os.path.isdir(src):
        raise SystemExit(f"Source folder not found: {src}")
    if os.path.commonpath([src, dst]) == src:
        raise SystemExit("--dst must not be inside --src")

    signer_dirs = sorted(d for d in os.listdir(src) if os.path.isdir(os.path.join(src, d)))
    print(f"Found {len(signer_dirs)} signer folders in {src}")

    # Pass 1: collect files and work out each signer folder's number.
    plan = []  # (signer_dir, label, path, take)
    signer_ids = {}
    used_ids = set()
    for sdir in signer_dirs:
        ids = Counter()
        for root, _, files in os.walk(os.path.join(src, sdir)):
            for name in files:
                if not name.lower().endswith(config.VIDEO_EXTENSIONS):
                    continue
                m = VIDEO_RE.match(os.path.splitext(name)[0])
                if m:
                    ids[int(m.group(1))] += 1
                label = normalize_label(os.path.basename(root))
                take = int(m.group(2)) if m else None
                plan.append((sdir, label, os.path.join(root, name), take))
        if ids:
            sid, n = ids.most_common(1)[0]
            if len(ids) > 1:
                print(f"  note: {sdir!r} mixes signer numbers {dict(ids)}; using s{sid}")
            if sid in used_ids:
                raise SystemExit(f"Signer number s{sid} is used by two folders ({sdir!r} and another). Fix the names first.")
            signer_ids[sdir] = sid
            used_ids.add(sid)
    for sdir in signer_dirs:
        if sdir not in signer_ids:  # no s<N> prefix anywhere: give it a fresh number
            sid = max(used_ids | {0}) + 1
            signer_ids[sdir] = sid
            used_ids.add(sid)
            print(f"  note: {sdir!r} has no s<N> file names; assigned s{sid}")

    # Pass 2: de-duplicate by content and copy.
    seen = {}  # hash -> output path
    taken = defaultdict(set)  # (label, sid) -> takes already written
    duplicates, renamed = [], []
    counts = defaultdict(Counter)  # sid -> label -> clips

    plan.sort(key=lambda p: (signer_ids[p[0]], p[1], p[3] if p[3] is not None else 10**6, p[2]))
    for i, (sdir, label, path, take) in enumerate(plan, 1):
        sid = signer_ids[sdir]
        digest = file_hash(path)
        if digest in seen:
            duplicates.append((path, seen[digest]))
            continue

        key = (label, sid)
        new_take = take
        if new_take is None or new_take in taken[key]:
            new_take = max(taken[key] | {0}) + 1
            renamed.append((path, f"s{sid}_t{new_take:02d}"))
        taken[key].add(new_take)

        ext = os.path.splitext(path)[1].lower()
        out = os.path.join(dst, label, f"s{sid}_t{new_take:02d}{ext}")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if not os.path.exists(out):
            if args.link:
                try:
                    os.link(path, out)
                except OSError:
                    shutil.copy2(path, out)
            else:
                shutil.copy2(path, out)
        seen[digest] = out
        counts[sid][label] += 1
        if i % 250 == 0:
            print(f"  {i}/{len(plan)} files checked")

    # Reports
    reports = os.path.join(config.ROOT, "reports")
    os.makedirs(reports, exist_ok=True)
    labels = sorted({l for c in counts.values() for l in c})
    sids = sorted(counts)
    with open(os.path.join(reports, "dataset_v2_counts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label"] + [f"s{s}" for s in sids] + ["total"])
        for l in labels:
            row = [counts[s][l] for s in sids]
            w.writerow([l] + row + [sum(row)])
    with open(os.path.join(reports, "dataset_v2_duplicates.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["duplicate (skipped)", "same content as"])
        w.writerows((_rel(a, src), _rel(b, dst)) for a, b in duplicates)
    with open(os.path.join(reports, "dataset_v2_renamed.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "saved as"])
        w.writerows((_rel(a, src), b) for a, b in renamed)

    total = sum(sum(c.values()) for c in counts.values())
    print("\nSigners:")
    for sdir in signer_dirs:
        sid = signer_ids[sdir]
        print(f"  s{sid:<2} {sdir.strip():<20} {sum(counts[sid].values()):5d} clips")
    print(f"\nLabels: {len(labels)}   unique clips: {total}   duplicates skipped: {len(duplicates)}   renamed: {len(renamed)}")
    thin = [(l, min(counts[s][l] for s in sids)) for l in labels if min(counts[s][l] for s in sids) < 5]
    if thin:
        print("Labels where some signer has fewer than 5 clips:", ", ".join(f"{l}({n})" for l, n in thin))
    missing = [(l, [f"s{s}" for s in sids if counts[s][l] == 0]) for l in labels]
    missing = [(l, m) for l, m in missing if m]
    if missing:
        print("Labels missing for some signers:", "; ".join(f"{l}: {', '.join(m)}" for l, m in missing))
    print(f"\nClean dataset: {dst}\nReports: {reports}")


if __name__ == "__main__":
    main()
