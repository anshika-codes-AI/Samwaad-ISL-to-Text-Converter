"""Bundle the code Colab needs into one small zip (no videos, no dataset).

    python tools/pack_for_colab.py                    # code only -> samwaad_colab.zip (~50 KB)
    python tools/pack_for_colab.py --with-landmarks   # also add a local landmarks_v2/ folder

Upload samwaad_colab.zip to My Drive, then open notebooks/samwaad_colab.ipynb in Colab.
The notebook reads the videos straight from your Drive folder (read-only), so nothing has
to be downloaded to the laptop.
"""

import argparse
import glob
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from samwaad import config  # noqa: E402

CODE = ["train_transformer.py", "extract_from_drive.py", "tools/clean_dataset.py", "tools/check_counts.py"] + sorted(
    os.path.relpath(p, ROOT).replace(os.sep, "/") for p in glob.glob(os.path.join(ROOT, "samwaad", "*.py"))
)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--with-landmarks", action="store_true", help="also pack the local landmarks_v2/ folder")
    p.add_argument("--out", default=os.path.join(ROOT, "samwaad_colab.zip"))
    args = p.parse_args()

    n = 0
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in CODE:
            z.write(os.path.join(ROOT, rel), rel)
        if args.with_landmarks:
            lm = config.LANDMARKS_V2_DIR
            if not os.path.isdir(lm):
                raise SystemExit(f"No landmarks at {lm}.")
            for root, _, files in os.walk(lm):
                for name in files:
                    if name.endswith(".npy") and not name.endswith(".tmp.npy"):
                        path = os.path.join(root, name)
                        z.write(path, os.path.join("landmarks_v2", os.path.relpath(path, lm)))
                        n += 1
    size = os.path.getsize(args.out)
    print(f"Packed {len(CODE)} code files" + (f" + {n} landmark files" if n else "") +
          f" -> {args.out} ({size / 1e3:.0f} KB)")
    print("Upload it to Google Drive (My Drive), then run notebooks/samwaad_colab.ipynb in Colab.")


if __name__ == "__main__":
    main()
