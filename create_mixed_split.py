import os
import shutil

SOURCE_ROOT = r"A:\Final_Samwaad\Final_Samwaad_preprocessing\processed_landmarks"
DEST_ROOT = r"A:\Final_Samwaad\Final_Samwaad_preprocessing\processed_mixed"

SPLITS = ["train", "val", "test"]

for split in SPLITS:
    os.makedirs(os.path.join(DEST_ROOT, split), exist_ok=True)

def get_file(src_split, label, filename):
    return os.path.join(SOURCE_ROOT, src_split, label, filename)

def copy_file(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)

for label in sorted(os.listdir(os.path.join(SOURCE_ROOT, "train"))):
    label_train_dir = os.path.join(SOURCE_ROOT, "train", label)

    if not os.path.isdir(label_train_dir):
        continue

    all_files = []

    for old_split in ["train", "val", "test"]:
        folder = os.path.join(SOURCE_ROOT, old_split, label)

        for file in os.listdir(folder):
            if file.endswith(".npy"):
                all_files.append((old_split, file))

    # Expected files:
    # s1_t1, s1_t2, s2_t1, s2_t2, s3_t1, s3_t2, s4_t1, s4_t2

    train_patterns = ["s1_t1", "s1_t2", "s2_t1", "s2_t2", "s3_t1", "s4_t1"]
    val_patterns = ["s3_t2"]
    test_patterns = ["s4_t2"]

    for old_split, file in all_files:
        name = os.path.splitext(file)[0].lower()

        if name in train_patterns:
            new_split = "train"
        elif name in val_patterns:
            new_split = "val"
        elif name in test_patterns:
            new_split = "test"
        else:
            print("Skipped unknown file pattern:", label, file)
            continue

        src = os.path.join(SOURCE_ROOT, old_split, label, file)
        dst = os.path.join(DEST_ROOT, new_split, label, file)

        copy_file(src, dst)

print("Mixed split created successfully.")
print("Output folder:", DEST_ROOT)