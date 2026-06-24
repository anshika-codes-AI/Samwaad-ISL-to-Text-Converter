import os

ROOT = "Final_Samwaad_preprocessing/processed_landmarks"
test_path = os.path.join(ROOT, "test")

for label in list(os.listdir(test_path)):
    old_path = os.path.join(test_path, label)

    if not os.path.isdir(old_path):
        continue

    new_label = label.replace(" ", "").upper()

    if label == new_label:
        continue

    temp_label = "__TEMP__" + new_label
    temp_path = os.path.join(test_path, temp_label)
    final_path = os.path.join(test_path, new_label)

    os.rename(old_path, temp_path)
    os.rename(temp_path, final_path)

    print(f"Renamed: {label} -> {new_label}")

print("Test folder case fixed.")