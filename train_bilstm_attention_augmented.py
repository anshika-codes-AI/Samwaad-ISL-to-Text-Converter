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
# Attention Layer
# =========================

class AttentionLayer(Layer):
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

    def call(self, inputs):
        score = tf.keras.backend.tanh(tf.keras.backend.dot(inputs, self.W) + self.b)
        weights = tf.keras.backend.softmax(score, axis=1)
        context = inputs * weights
        return tf.keras.backend.sum(context, axis=1)


# =========================
# Landmark Augmentation
# =========================

def augment_landmarks(x):
    x = x.copy()

    # small Gaussian noise
    if np.random.rand() < 0.7:
        noise = np.random.normal(0, 0.015, x.shape)
        x += noise

    # small scale jitter
    if np.random.rand() < 0.5:
        scale = np.random.uniform(0.95, 1.05)
        x *= scale

    # small translation shift
    if np.random.rand() < 0.5:
        shift = np.random.normal(0, 0.02, (1, x.shape[1]))
        x += shift

    # time masking: hide few frames
    if np.random.rand() < 0.4:
        num_mask = np.random.randint(1, 4)
        indices = np.random.choice(x.shape[0], num_mask, replace=False)
        for idx in indices:
            if idx > 0:
                x[idx] = x[idx - 1]

    # frame dropout style smoothing
    if np.random.rand() < 0.4:
        idx = np.random.randint(1, x.shape[0])
        x[idx] = x[idx - 1]

    return x.astype(np.float32)


class LandmarkDataGenerator(tf.keras.utils.Sequence):
    def __init__(self, X, y, batch_size=16, augment=True, shuffle=True):
        self.X = X
        self.y = y
        self.batch_size = batch_size
        self.augment = augment
        self.shuffle = shuffle
        self.indices = np.arange(len(X))
        self.on_epoch_end()

    def __len__(self):
        return int(np.ceil(len(self.X) / self.batch_size))

    def __getitem__(self, index):
        batch_idx = self.indices[index * self.batch_size:(index + 1) * self.batch_size]

        batch_X = self.X[batch_idx].copy()
        batch_y = self.y[batch_idx]

        if self.augment:
            batch_X = np.array([augment_landmarks(x) for x in batch_X], dtype=np.float32)

        return batch_X, batch_y

    def on_epoch_end(self):
        if self.shuffle:
            np.random.shuffle(self.indices)


# =========================
# Paths
# =========================

MODEL_DIR = "models_augmented/bilstm_attention_augmented"
os.makedirs(MODEL_DIR, exist_ok=True)


# =========================
# Load Data
# =========================

X_train = np.load("X_train.npy").astype(np.float32)
y_train = np.load("y_train.npy")

X_val = np.load("X_val.npy").astype(np.float32)
y_val = np.load("y_val.npy")

with open("label_map.json", "r") as f:
    label_map = json.load(f)

NUM_CLASSES = len(label_map)

print("X_train:", X_train.shape)
print("X_val:", X_val.shape)
print("Classes:", NUM_CLASSES)


# =========================
# Generators
# =========================

train_gen = LandmarkDataGenerator(
    X_train,
    y_train,
    batch_size=16,
    augment=True,
    shuffle=True
)

val_gen = LandmarkDataGenerator(
    X_val,
    y_val,
    batch_size=16,
    augment=False,
    shuffle=False
)


# =========================
# Model
# =========================

inputs = Input(shape=(32, 225))

x = Bidirectional(LSTM(128, return_sequences=True))(inputs)
x = BatchNormalization()(x)
x = Dropout(0.45)(x)

x = Bidirectional(LSTM(64, return_sequences=True))(x)
x = BatchNormalization()(x)
x = Dropout(0.35)(x)

x = AttentionLayer()(x)

x = Dense(128, activation="relu")(x)
x = BatchNormalization()(x)
x = Dropout(0.45)(x)

x = Dense(64, activation="relu")(x)
x = Dropout(0.35)(x)

outputs = Dense(NUM_CLASSES, activation="softmax")(x)

model = Model(inputs, outputs)

model.compile(
    optimizer=Adam(learning_rate=0.0005),
    loss="sparse_categorical_crossentropy",
    metrics=[
        "accuracy",
        tf.keras.metrics.SparseTopKCategoricalAccuracy(k=3, name="top3_accuracy")
    ]
)

model.summary()

with open(os.path.join(MODEL_DIR, "model_summary.txt"), "w", encoding="utf-8") as f:
    model.summary(print_fn=lambda line: f.write(line + "\n"))


# =========================
# Callbacks
# =========================

callbacks = [
    EarlyStopping(
        monitor="val_loss",
        patience=35,
        restore_best_weights=True
    ),
    ModelCheckpoint(
        os.path.join(MODEL_DIR, "best_bilstm_attention_augmented.keras"),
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
    train_gen,
    validation_data=val_gen,
    epochs=200,
    callbacks=callbacks,
    verbose=1
)

model.save(os.path.join(MODEL_DIR, "final_bilstm_attention_augmented.keras"))


# =========================
# Save History
# =========================

history_df = pd.DataFrame(history.history)
history_df.to_csv(
    os.path.join(MODEL_DIR, "training_history.csv"),
    index=False
)


# =========================
# Plots
# =========================

plt.figure(figsize=(8, 5))
plt.plot(history.history["accuracy"], label="Train Accuracy")
plt.plot(history.history["val_accuracy"], label="Val Accuracy")
plt.plot(history.history["top3_accuracy"], label="Train Top-3")
plt.plot(history.history["val_top3_accuracy"], label="Val Top-3")
plt.title("BiLSTM + Attention Augmented Accuracy")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.legend()
plt.grid(True)
plt.savefig(os.path.join(MODEL_DIR, "accuracy_plot.png"), dpi=300)
plt.close()

plt.figure(figsize=(8, 5))
plt.plot(history.history["loss"], label="Train Loss")
plt.plot(history.history["val_loss"], label="Val Loss")
plt.title("BiLSTM + Attention Augmented Loss")
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.legend()
plt.grid(True)
plt.savefig(os.path.join(MODEL_DIR, "loss_plot.png"), dpi=300)
plt.close()


summary = {
    "model": "BiLSTM + Attention + Landmark Augmentation",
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

with open(os.path.join(MODEL_DIR, "training_summary.json"), "w") as f:
    json.dump(summary, f, indent=4)

print("\nTraining complete.")
print("Saved in:", MODEL_DIR)