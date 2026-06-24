import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import tensorflow as tf

from tensorflow.keras.layers import (
    Input, Dense, Dropout, BatchNormalization,
    LSTM, Bidirectional, Layer
)
from tensorflow.keras.models import Model
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from tensorflow.keras.optimizers import Adam


# =========================
# Custom Attention Layer
# =========================

class AttentionLayer(Layer):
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
# Paths
# =========================

MODEL_DIR = "models/bilstm_attention"
os.makedirs(MODEL_DIR, exist_ok=True)


# =========================
# Load Data
# =========================

X_train = np.load("X_train.npy")
y_train = np.load("y_train.npy")

X_val = np.load("X_val.npy")
y_val = np.load("y_val.npy")

with open("label_map.json", "r") as f:
    label_map = json.load(f)

NUM_CLASSES = len(label_map)

print("X_train:", X_train.shape)
print("y_train:", y_train.shape)
print("X_val:", X_val.shape)
print("y_val:", y_val.shape)
print("Classes:", NUM_CLASSES)


# =========================
# Build BiLSTM + Attention Model
# =========================

inputs = Input(shape=(32, 225))

x = Bidirectional(LSTM(128, return_sequences=True))(inputs)
x = BatchNormalization()(x)
x = Dropout(0.4)(x)

x = Bidirectional(LSTM(64, return_sequences=True))(x)
x = BatchNormalization()(x)
x = Dropout(0.3)(x)

x = AttentionLayer()(x)

x = Dense(128, activation="relu")(x)
x = BatchNormalization()(x)
x = Dropout(0.4)(x)

x = Dense(64, activation="relu")(x)
x = Dropout(0.3)(x)

outputs = Dense(NUM_CLASSES, activation="softmax")(x)

model = Model(inputs, outputs)

model.compile(
    optimizer=Adam(learning_rate=0.0005),
    loss="sparse_categorical_crossentropy",
    metrics=[
        "accuracy",
        tf.keras.metrics.SparseTopKCategoricalAccuracy(
            k=3,
            name="top3_accuracy"
        )
    ]
)


# =========================
# Save Model Summary
# =========================

model.summary()

with open(os.path.join(MODEL_DIR, "bilstm_attention_summary.txt"), "w", encoding="utf-8") as f:
    model.summary(print_fn=lambda line: f.write(line + "\n"))


# =========================
# Callbacks
# =========================

callbacks = [
    EarlyStopping(
        monitor="val_loss",
        patience=30,
        restore_best_weights=True
    ),

    ModelCheckpoint(
        filepath=os.path.join(MODEL_DIR, "best_bilstm_attention.keras"),
        monitor="val_accuracy",
        save_best_only=True,
        mode="max",
        verbose=1
    ),

    ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=10,
        min_lr=1e-6,
        verbose=1
    )
]


# =========================
# Train
# =========================

history = model.fit(
    X_train,
    y_train,
    validation_data=(X_val, y_val),
    epochs=180,
    batch_size=16,
    callbacks=callbacks,
    verbose=1
)


# =========================
# Save Final Model
# =========================

model.save(os.path.join(MODEL_DIR, "final_bilstm_attention.keras"))


# =========================
# Save Training History
# =========================

history_df = pd.DataFrame(history.history)
history_df.to_csv(
    os.path.join(MODEL_DIR, "bilstm_attention_training_history.csv"),
    index=False
)


# =========================
# Save Accuracy Plot
# =========================

plt.figure(figsize=(8, 5))
plt.plot(history.history["accuracy"], label="Train Accuracy")
plt.plot(history.history["val_accuracy"], label="Validation Accuracy")
plt.plot(history.history["top3_accuracy"], label="Train Top-3 Accuracy")
plt.plot(history.history["val_top3_accuracy"], label="Validation Top-3 Accuracy")
plt.title("BiLSTM + Attention Accuracy")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.legend()
plt.grid(True)
plt.savefig(
    os.path.join(MODEL_DIR, "bilstm_attention_accuracy_plot.png"),
    dpi=300
)
plt.close()


# =========================
# Save Loss Plot
# =========================

plt.figure(figsize=(8, 5))
plt.plot(history.history["loss"], label="Train Loss")
plt.plot(history.history["val_loss"], label="Validation Loss")
plt.title("BiLSTM + Attention Loss")
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.legend()
plt.grid(True)
plt.savefig(
    os.path.join(MODEL_DIR, "bilstm_attention_loss_plot.png"),
    dpi=300
)
plt.close()


# =========================
# Save Training Summary
# =========================

summary = {
    "model": "BiLSTM + Attention",
    "input_shape": str(X_train.shape[1:]),
    "num_classes": NUM_CLASSES,
    "train_samples": int(len(X_train)),
    "val_samples": int(len(X_val)),
    "best_val_accuracy": float(max(history.history["val_accuracy"])),
    "best_val_top3_accuracy": float(max(history.history["val_top3_accuracy"])),
    "best_val_loss": float(min(history.history["val_loss"])),
    "epochs_trained": int(len(history.history["loss"])),
    "batch_size": 16,
    "learning_rate": 0.0005
}

with open(os.path.join(MODEL_DIR, "bilstm_attention_training_summary.json"), "w") as f:
    json.dump(summary, f, indent=4)


print("\nTraining complete.")
print("Best model saved at:", os.path.join(MODEL_DIR, "best_bilstm_attention.keras"))
print("Final model saved at:", os.path.join(MODEL_DIR, "final_bilstm_attention.keras"))
print("Results saved in:", MODEL_DIR)