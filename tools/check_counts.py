"""Check that every signer has the expected number of videos for every word. Read-only.

    python tools/check_counts.py --src "/content/drive/MyDrive/Samwaad_Dataset" \
                                 --out "/content/drive/MyDrive/samwaad_work/landmarks_v2"
    python tools/check_counts.py ... --expected 15

Counts the videos in each folder (all are used for training) and how many are duplicates (by content,
same as extract_from_drive.py, sharing its hash cache in --out so it is fast after the first run).
Writes <out>/_count_check.csv and prints only what is wrong: words with too few or too many
videos, and words a signer has not recorded at all.
"""

import argparse
import csv
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from extract_from_drive import build_plan, is_video  # noqa: E402
from tools.clean_dataset import normalize_label  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--src", required=True, help="raw dataset folder (only read)")
    p.add_argument("--out", required=True, help="folder for the report and hash cache (not inside --src)")
    p.add_argument("--expected", type=int, default=15, help="videos per word per signer")
    args = p.parse_args()

    src, out = os.path.abspath(args.src), os.path.abspath(args.out)
    if os.path.commonpath([src, out]) == src:
        raise SystemExit("--out must be outside --src (the dataset folder is never written to)")
    os.makedirs(out, exist_ok=True)

    # Files per signer folder and word, as they are in the folder
    files = defaultdict(Counter)
    for sdir in sorted(d for d in os.listdir(src) if os.path.isdir(os.path.join(src, d))):
        for root, _, names in os.walk(os.path.join(src, sdir)):
            for name in names:
                if is_video(os.path.join(root, name)):
                    files[sdir][normalize_label(os.path.basename(root))] += 1

    # Unique recordings (duplicates removed), same logic as the extractor
    plan, dups, signer_ids = build_plan(src, os.path.join(out, "_hash_cache.json"))
    unique = defaultdict(Counter)
    for _, _, sid, label in plan:
        unique[sid][label] += 1

    sdirs = sorted(signer_ids, key=signer_ids.get)
    labels = sorted({l for c in files.values() for l in c})
    rows, problems = [], defaultdict(list)
    for label in labels:
        row = [label]
        for sdir in sdirs:
            sid = signer_ids[sdir]
            f, u = files[sdir][label], unique[sid][label]
            row += [f, u]
            if f != args.expected:
                problems[sdir].append((label, f, u))
        rows.append(row)

    path = os.path.join(out, "_count_check.csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        head = ["word"]
        for sdir in sdirs:
            head += [f"s{signer_ids[sdir]} files", f"s{signer_ids[sdir]} unique"]
        w.writerow(head)
        w.writerows(rows)

    print(f"\n{len(labels)} words, {len(sdirs)} signers, expected {args.expected} videos per word per signer")
    print(f"{sum(sum(c.values()) for c in files.values())} video files, all used for training "
          f"({len(plan)} unique recordings + {len(dups)} duplicate copies)\n")
    for sdir in sdirs:
        sid = signer_ids[sdir]
        bad = problems[sdir]
        missing = [l for l, f, u in bad if f == 0]
        short = [(l, f, u) for l, f, u in bad if 0 < f < args.expected]
        extra = [(l, f, u) for l, f, u in bad if f > args.expected]
        ok = len(labels) - len(bad)
        print(f"s{sid} {sdir.strip()}: {ok}/{len(labels)} words OK, {sum(files[sdir].values())} videos")
        if missing:
            print(f"   not recorded ({len(missing)}): {', '.join(missing)}")
        for name, group in (("too few", short), ("too many", extra)):
            if group:
                print(f"   {name} ({len(group)}): " + ", ".join(
                    f"{l} {f}" + (f" ({f - u} of them duplicates)" if f != u else "") for l, f, u in group))
    print(f"\nFull table: {path}")


if __name__ == "__main__":
    main()
