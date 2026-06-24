import os
import numpy as np

ROOT = "Final_Samwaad_preprocessing/processed_landmarks"
EXPECTED_SHAPE = (32, 225)

total = 0
bad_shape = 0
nan_files = 0

for split in ["train", "val", "test"]:
    split_path = os.path.join(ROOT, split)

    for label in os.listdir(split_path):
        label_path = os.path.join(split_path, label)

        for file in os.listdir(label_path):
            if file.endswith(".npy"):
                path = os.path.join(label_path, file)
                x = np.load(path)
                total += 1

                if x.shape != EXPECTED_SHAPE:
                    print("Wrong shape:", path, x.shape)
                    bad_shape += 1

                if np.isnan(x).any():
                    print("NaN found:", path)
                    nan_files += 1

print("Total .npy files:", total)
print("Bad shape files:", bad_shape)
print("NaN files:", nan_files)