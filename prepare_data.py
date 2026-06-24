import os
import json
import numpy as np

ROOT = r"A:\Final_Samwaad\Final_Samwaad_preprocessing\processed_mixed"

with open(r"A:\Final_Samwaad\Final_Samwaad_preprocessing\label_map.json", "r") as f:
    label_map = json.load(f)


def load_split(split):

    X = []
    y = []

    split_path = os.path.join(ROOT, split)

    for label in sorted(os.listdir(split_path)):

        label_path = os.path.join(split_path, label)

        if not os.path.isdir(label_path):
            continue

        label_id = label_map[label]

        for file in os.listdir(label_path):

            if not file.endswith(".npy"):
                continue

            path = os.path.join(label_path, file)

            data = np.load(path)

            X.append(data)
            y.append(label_id)

    X = np.array(X, dtype=np.float32)
    y = np.array(y, dtype=np.int32)

    return X, y


X_train, y_train = load_split("train")
X_val, y_val = load_split("val")
X_test, y_test = load_split("test")

print("\nTRAIN")
print(X_train.shape)
print(y_train.shape)

print("\nVAL")
print(X_val.shape)
print(y_val.shape)

print("\nTEST")
print(X_test.shape)
print(y_test.shape)

np.save("X_train.npy", X_train)
np.save("y_train.npy", y_train)

np.save("X_val.npy", X_val)
np.save("y_val.npy", y_val)

np.save("X_test.npy", X_test)
np.save("y_test.npy", y_test)

print("\nSaved Successfully.")