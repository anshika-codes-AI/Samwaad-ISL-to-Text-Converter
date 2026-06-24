import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import tensorflow as tf

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    top_k_accuracy_score
)

# =========================
# Paths
# =========================

MODEL_PATH = "A:\\Final_Samwaad\\Final_Samwaad_preprocessing\\models_augmented\\bilstm_attention_augmented\\best_bilstm_attention_augmented.keras"
EVAL_DIR = "A:\\Final_Samwaad\\Final_Samwaad_preprocessing\\models_augmented\\bilstm_attention_augmented\\evaluation"

os.makedirs(EVAL_DIR, exist_ok=True)

# =========================
# Load Data
# =========================

X_test = np.load("X_test.npy")
y_test = np.load("y_test.npy")

with open("label_map.json", "r") as f:
    label_map = json.load(f)

idx_to_label = {v: k for k, v in label_map.items()}
class_names = [idx_to_label[i] for i in range(len(idx_to_label))]

print("X_test:", X_test.shape)
print("y_test:", y_test.shape)
print("Classes:", len(class_names))

# =========================
# Custom Attention Layer
# =========================

class AttentionLayer(tf.keras.layers.Layer):
    def __init__(self, **kwargs):
        super(AttentionLayer, self).__init__(**kwargs)

    def build(self, input_shape):
        self.W = self.add_weight(
            name="attention_weight",
            shape=(input_shape[-1], 1),
            initializer="glorot_uniform",
            trainable=True
        )
        self.b = self.add_weight(
            name="attention_bias",
            shape=(input_shape[1], 1),
            initializer="zeros",
            trainable=True
        )
        super(AttentionLayer, self).build(input_shape)

    def call(self, inputs):
        score = tf.keras.backend.tanh(
            tf.keras.backend.dot(inputs, self.W) + self.b
        )
        attention_weights = tf.keras.backend.softmax(score, axis=1)
        context_vector = inputs * attention_weights
        context_vector = tf.keras.backend.sum(context_vector, axis=1)
        return context_vector

# =========================
# Load Model
# =========================

model = tf.keras.models.load_model(
    MODEL_PATH,
    custom_objects={"AttentionLayer": AttentionLayer}
)

print("Model loaded successfully.")

# =========================
# Predict
# =========================

probs = model.predict(X_test)
y_pred = np.argmax(probs, axis=1)

# =========================
# Metrics
# =========================

test_accuracy = accuracy_score(y_test, y_pred)

test_top3_accuracy = top_k_accuracy_score(
    y_test,
    probs,
    k=3,
    labels=list(range(len(class_names)))
)

print("\nTest Accuracy:", test_accuracy)
print("Test Top-3 Accuracy:", test_top3_accuracy)

# =========================
# Save Metrics JSON
# =========================

metrics = {
    "model": "BiLSTM + Attention",
    "test_samples": int(len(X_test)),
    "num_classes": int(len(class_names)),
    "test_accuracy": float(test_accuracy),
    "test_top3_accuracy": float(test_top3_accuracy)
}

with open(os.path.join(EVAL_DIR, "final_test_metrics.json"), "w") as f:
    json.dump(metrics, f, indent=4)

# =========================
# Classification Report
# =========================

report = classification_report(
    y_test,
    y_pred,
    target_names=class_names,
    zero_division=0
)

print("\nClassification Report:\n")
print(report)

with open(os.path.join(EVAL_DIR, "classification_report.txt"), "w", encoding="utf-8") as f:
    f.write(report)

# =========================
# Confusion Matrix
# =========================

cm = confusion_matrix(y_test, y_pred)

np.save(os.path.join(EVAL_DIR, "confusion_matrix.npy"), cm)

plt.figure(figsize=(22, 20))
plt.imshow(cm, interpolation="nearest")
plt.title("Confusion Matrix - BiLSTM + Attention")
plt.colorbar()

tick_marks = np.arange(len(class_names))
plt.xticks(tick_marks, class_names, rotation=90, fontsize=6)
plt.yticks(tick_marks, class_names, fontsize=6)

plt.xlabel("Predicted Label")
plt.ylabel("True Label")
plt.tight_layout()

plt.savefig(os.path.join(EVAL_DIR, "confusion_matrix.png"), dpi=300)
plt.close()

# =========================
# Save Test Predictions
# =========================

rows = []

for i in range(len(y_test)):
    true_id = int(y_test[i])
    pred_id = int(y_pred[i])

    top3_ids = np.argsort(probs[i])[-3:][::-1]

    rows.append({
        "sample_index": i,
        "true_label": idx_to_label[true_id],
        "predicted_label": idx_to_label[pred_id],
        "confidence": float(probs[i][pred_id]),
        "correct": bool(true_id == pred_id),
        "top1_label": idx_to_label[int(top3_ids[0])],
        "top1_confidence": float(probs[i][top3_ids[0]]),
        "top2_label": idx_to_label[int(top3_ids[1])],
        "top2_confidence": float(probs[i][top3_ids[1]]),
        "top3_label": idx_to_label[int(top3_ids[2])],
        "top3_confidence": float(probs[i][top3_ids[2]])
    })

pred_df = pd.DataFrame(rows)
pred_df.to_csv(os.path.join(EVAL_DIR, "test_predictions.csv"), index=False)

# =========================
# Save Wrong Predictions Only
# =========================

wrong_df = pred_df[pred_df["correct"] == False]
wrong_df.to_csv(os.path.join(EVAL_DIR, "wrong_predictions.csv"), index=False)

print("\nEvaluation complete.")
print("Results saved in:", EVAL_DIR)
print("Wrong predictions:", len(wrong_df))