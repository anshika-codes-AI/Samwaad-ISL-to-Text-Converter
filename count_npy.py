import os
import pandas as pd

ROOT = r"A:\Final_Samwaad\Final_Samwaad_preprocessing\processed_mixed"

rows = []

for split in ["train", "val", "test"]:
    split_path = os.path.join(ROOT, split)

    for label in sorted(os.listdir(split_path)):
        label_path = os.path.join(split_path, label)

        if not os.path.isdir(label_path):
            continue

        count = len([f for f in os.listdir(label_path) if f.endswith(".npy")])

        rows.append({
            "split": split,
            "label": label,
            "count": count
        })

df = pd.DataFrame(rows)

print(df.to_string(index=False))
df.to_csv("processed_counts.csv", index=False)

print("\nTotal:", df["count"].sum())
print("\nMismatches:")
print(df[
    ((df["split"] == "train") & (df["count"] != 4)) |
    ((df["split"] == "val") & (df["count"] != 2)) |
    ((df["split"] == "test") & (df["count"] != 2))
].to_string(index=False))
