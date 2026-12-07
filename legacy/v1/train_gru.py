import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import tensorflow as tf

from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import GRU, Dense, Dropout, BatchNormalization, Input
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from tensorflow.keras.optimizers import Adam

from samwaad import config

# =========================
# Paths
# =========================

MODEL_DIR = os.path.join(config.ROOT, "models", "gru")
os.makedirs(MODEL_DIR, exist_ok=True)

# =========================
# Load Data
# =========================

X_train = np.load(os.path.join(config.ARRAYS_DIR, "X_train.npy"))
y_train = np.load(os.path.join(config.ARRAYS_DIR, "y_train.npy"))

X_val = np.load(os.path.join(config.ARRAYS_DIR, "X_val.npy"))
y_val = np.load(os.path.join(config.ARRAYS_DIR, "y_val.npy"))

with open(config.LABEL_MAP_PATH, "r") as f:
    label_map = json.load(f)

NUM_CLASSES = len(label_map)

print("X_train:", X_train.shape)
print("y_train:", y_train.shape)
print("X_val:", X_val.shape)
print("y_val:", y_val.shape)
print("Classes:", NUM_CLASSES)

# =========================
# Build GRU Model
# =========================

model = Sequential([
    Input(shape=(config.SEQ_LEN, config.FEATURE_DIM)),

    GRU(128, return_sequences=True),
    BatchNormalization(),
    Dropout(0.4),

    GRU(64),
    BatchNormalization(),
    Dropout(0.3),

    Dense(128, activation="relu"),
    Dropout(0.3),

    Dense(NUM_CLASSES, activation="softmax")
])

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

with open(os.path.join(MODEL_DIR, "gru_model_summary.txt"), "w", encoding="utf-8") as f:
    model.summary(print_fn=lambda x: f.write(x + "\n"))

# =========================
# Callbacks
# =========================

callbacks = [
    EarlyStopping(
        monitor="val_loss",
        patience=25,
        restore_best_weights=True
    ),

    ModelCheckpoint(
        filepath=os.path.join(MODEL_DIR, "best_gru.keras"),
        monitor="val_loss",
        save_best_only=True,
        mode="min",
        verbose=1
    ),

    ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=8,
        min_lr=1e-6,
        verbose=1
    )
]

# =========================
# Train Model
# =========================

history = model.fit(
    X_train,
    y_train,
    validation_data=(X_val, y_val),
    epochs=150,
    batch_size=16,
    callbacks=callbacks,
    verbose=1
)

# =========================
# Save Final Model
# =========================

model.save(os.path.join(MODEL_DIR, "final_gru.keras"))

# =========================
# Save Training History
# =========================

history_df = pd.DataFrame(history.history)
history_df.to_csv(
    os.path.join(MODEL_DIR, "gru_training_history.csv"),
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
plt.title("GRU Training Accuracy")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.legend()
plt.grid(True)
plt.savefig(os.path.join(MODEL_DIR, "gru_accuracy_plot.png"), dpi=300)
plt.close()

# =========================
# Save Loss Plot
# =========================

plt.figure(figsize=(8, 5))
plt.plot(history.history["loss"], label="Train Loss")
plt.plot(history.history["val_loss"], label="Validation Loss")
plt.title("GRU Training Loss")
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.legend()
plt.grid(True)
plt.savefig(os.path.join(MODEL_DIR, "gru_loss_plot.png"), dpi=300)
plt.close()

# =========================
# Save Final Training Summary
# =========================

best_val_acc = max(history.history["val_accuracy"])
best_val_top3 = max(history.history["val_top3_accuracy"])
best_val_loss = min(history.history["val_loss"])

summary = {
    "model": "GRU",
    "input_shape": str(X_train.shape[1:]),
    "num_classes": NUM_CLASSES,
    "train_samples": len(X_train),
    "val_samples": len(X_val),
    "best_val_accuracy": float(best_val_acc),
    "best_val_top3_accuracy": float(best_val_top3),
    "best_val_loss": float(best_val_loss),
    "epochs_trained": len(history.history["loss"]),
    "batch_size": 16,
    "learning_rate": 0.0005
}

with open(os.path.join(MODEL_DIR, "gru_training_summary.json"), "w") as f:
    json.dump(summary, f, indent=4)

print("\nTraining complete.")
print("Saved best model:", os.path.join(MODEL_DIR, "best_gru.keras"))
print("Saved final model:", os.path.join(MODEL_DIR, "final_gru.keras"))
print("Saved training results in:", MODEL_DIR)