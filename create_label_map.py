import os
import json

ROOT = "Final_Samwaad_preprocessing/processed_landmarks"

train_path = os.path.join(ROOT, "train")

labels = sorted([
    label for label in os.listdir(train_path)
    if os.path.isdir(os.path.join(train_path, label))
])

label_map = {label: idx for idx, label in enumerate(labels)}

with open("label_map.json", "w") as f:
    json.dump(label_map, f, indent=4)

print("label_map.json created")
print("Total classes:", len(label_map))

print("\nFirst 10 labels:")
for label, idx in list(label_map.items())[:10]:
    print(label, "->", idx)