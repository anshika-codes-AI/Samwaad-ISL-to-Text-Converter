"""Step 4: score a trained model on a split.

Defaults to the model the backend serves (config.MODEL_PATH) and the test split.
Results go to <model folder>/evaluation_<split>/.

    python -m legacy.v1.evaluate
    python -m legacy.v1.evaluate --model models/bilstm_attention_augmented/best_bilstm_attention_augmented.keras
    python -m legacy.v1.evaluate --split val
"""

import argparse
import json
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, top_k_accuracy_score

from samwaad import config
from samwaad.model_layers import load_model


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default=config.LEGACY_MODEL_PATH)
    parser.add_argument("--split", default="test", choices=["train", "val", "test"])
    args = parser.parse_args()

    model_path = os.path.abspath(args.model)
    eval_dir = os.path.join(os.path.dirname(model_path), f"evaluation_{args.split}")
    os.makedirs(eval_dir, exist_ok=True)

    X = np.load(os.path.join(config.ARRAYS_DIR, f"X_{args.split}.npy"))
    y = np.load(os.path.join(config.ARRAYS_DIR, f"y_{args.split}.npy"))
    manifest = pd.read_csv(os.path.join(config.ARRAYS_DIR, f"{args.split}_manifest.csv"))

    with open(config.LABEL_MAP_PATH) as f:
        label_map = json.load(f)
    idx_to_label = {v: k for k, v in label_map.items()}
    class_names = [idx_to_label[i] for i in range(len(idx_to_label))]
    all_ids = list(range(len(class_names)))

    model = load_model(model_path)
    if model.output_shape[-1] != len(class_names):
        raise SystemExit(f"Model has {model.output_shape[-1]} outputs but label_map.json has "
                         f"{len(class_names)} labels. They must come from the same training run.")

    probs = model.predict(X, verbose=0)
    y_pred = np.argmax(probs, axis=1)

    accuracy = accuracy_score(y, y_pred)
    top3 = top_k_accuracy_score(y, probs, k=3, labels=all_ids)

    manifest["correct"] = y_pred == y
    per_signer = manifest.groupby("signer")["correct"].agg(["mean", "count"])

    print(f"\nModel: {model_path}")
    print(f"Split: {args.split} ({len(X)} samples, signers {sorted(manifest['signer'].unique().tolist())})")
    print(f"Accuracy:       {accuracy:.4f}")
    print(f"Top-3 accuracy: {top3:.4f}")
    print("\nAccuracy per signer:")
    print(per_signer.rename(columns={"mean": "accuracy", "count": "samples"}).to_string())

    metrics = {
        "model": model_path,
        "split": args.split,
        "samples": int(len(X)),
        "num_classes": len(class_names),
        "accuracy": float(accuracy),
        "top3_accuracy": float(top3),
        "accuracy_per_signer": {str(k): float(v) for k, v in per_signer["mean"].items()},
    }
    with open(os.path.join(eval_dir, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=4)

    report = classification_report(y, y_pred, labels=all_ids, target_names=class_names, zero_division=0)
    with open(os.path.join(eval_dir, "classification_report.txt"), "w", encoding="utf-8") as f:
        f.write(report)

    cm = confusion_matrix(y, y_pred, labels=all_ids)
    np.save(os.path.join(eval_dir, "confusion_matrix.npy"), cm)

    plt.figure(figsize=(22, 20))
    plt.imshow(cm, interpolation="nearest")
    plt.title(f"Confusion matrix ({args.split})")
    plt.colorbar()
    ticks = np.arange(len(class_names))
    plt.xticks(ticks, class_names, rotation=90, fontsize=6)
    plt.yticks(ticks, class_names, fontsize=6)
    plt.xlabel("Predicted label")
    plt.ylabel("True label")
    plt.tight_layout()
    plt.savefig(os.path.join(eval_dir, "confusion_matrix.png"), dpi=300)
    plt.close()

    rows = []
    for i in range(len(y)):
        top3_ids = np.argsort(probs[i])[-3:][::-1]
        row = {
            "video_id": manifest.loc[i, "video_id"],
            "signer": manifest.loc[i, "signer"],
            "true_label": idx_to_label[int(y[i])],
            "predicted_label": idx_to_label[int(y_pred[i])],
            "confidence": float(probs[i][y_pred[i]]),
            "correct": bool(y[i] == y_pred[i]),
        }
        for rank, idx in enumerate(top3_ids, start=1):
            row[f"top{rank}_label"] = idx_to_label[int(idx)]
            row[f"top{rank}_confidence"] = float(probs[i][idx])
        rows.append(row)

    predictions = pd.DataFrame(rows)
    predictions.to_csv(os.path.join(eval_dir, "predictions.csv"), index=False)
    predictions[~predictions["correct"]].to_csv(os.path.join(eval_dir, "wrong_predictions.csv"), index=False)

    print("\nResults saved in:", eval_dir)


if __name__ == "__main__":
    main()
