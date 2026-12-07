"""Rebuild label_map.json from the label folders in LANDMARKS_DIR.

Same as `python -m legacy.v1.prepare_data --rebuild-label-map`. The model must be retrained
after the label map changes.
"""

import json
import os

from samwaad import config
from samwaad.landmarks import normalize_label

labels = sorted({
    normalize_label(os.path.basename(folder))
    for folder, _, files in os.walk(config.LANDMARKS_DIR)
    if any(name.endswith(".npy") for name in files)
})

if not labels:
    raise SystemExit(f"No landmark files found in {config.LANDMARKS_DIR}")

label_map = {label: idx for idx, label in enumerate(labels)}

with open(config.LABEL_MAP_PATH, "w") as f:
    json.dump(label_map, f, indent=4)

print(f"Wrote {config.LABEL_MAP_PATH} with {len(label_map)} labels")
