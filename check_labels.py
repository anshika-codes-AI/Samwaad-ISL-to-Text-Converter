import os

ROOT = "Final_Samwaad_preprocessing/processed_landmarks"

train_labels = set(os.listdir(os.path.join(ROOT, "train")))
val_labels = set(os.listdir(os.path.join(ROOT, "val")))
test_labels = set(os.listdir(os.path.join(ROOT, "test")))

print("In val but not train:")
print(sorted(val_labels - train_labels))

print("\nIn test but not train:")
print(sorted(test_labels - train_labels))

print("\nIn train but not val:")
print(sorted(train_labels - val_labels))

print("\nIn train but not test:")
print(sorted(train_labels - test_labels))