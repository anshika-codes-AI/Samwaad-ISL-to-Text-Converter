"""1D-CNN + Transformer for isolated sign recognition from landmark sequences.

Same family as the winning solution of Google's Isolated Sign Language Recognition
competition (Kaggle, 2023): stacks of depthwise temporal convolutions with efficient
channel attention, interleaved with Transformer blocks, then masked average pooling.
Padding frames (all-zero rows from samwaad.features) are masked everywhere.
"""

import keras
from keras import layers, ops


@keras.saving.register_keras_serializable(package="samwaad")
class FrameMask(layers.Layer):
    """(B, T, F) -> (B, T, 1) float mask: 1 for real frames, 0 for padding."""

    def call(self, x):
        return ops.cast(ops.any(ops.not_equal(x, 0.0), axis=-1, keepdims=True), x.dtype)


@keras.saving.register_keras_serializable(package="samwaad")
class ECA(layers.Layer):
    """Efficient channel attention over the (masked) time average."""

    def __init__(self, kernel_size=5, **kwargs):
        super().__init__(**kwargs)
        self.kernel_size = kernel_size
        self.conv = layers.Conv1D(1, kernel_size, padding="same", use_bias=False)

    def call(self, x, mask):
        pooled = ops.sum(x * mask, axis=1) / ops.maximum(ops.sum(mask, axis=1), 1.0)  # (B, C)
        w = self.conv(ops.expand_dims(pooled, -1))  # (B, C, 1)
        w = ops.sigmoid(ops.squeeze(w, -1))
        return x * ops.expand_dims(w, 1)

    def get_config(self):
        return {**super().get_config(), "kernel_size": self.kernel_size}


@keras.saving.register_keras_serializable(package="samwaad")
class MaskedAttention(layers.Layer):
    """Pre-norm multi-head self-attention that ignores padded frames."""

    def __init__(self, dim, heads=4, dropout=0.2, **kwargs):
        super().__init__(**kwargs)
        self.dim, self.heads, self.dropout = dim, heads, dropout
        self.norm = layers.LayerNormalization(epsilon=1e-6)
        self.mha = layers.MultiHeadAttention(heads, key_dim=dim // heads, dropout=dropout)

    def call(self, x, mask, training=None):
        m = ops.squeeze(mask, -1) > 0  # (B, T)
        attn_mask = ops.logical_and(ops.expand_dims(m, 1), ops.expand_dims(m, 2))  # (B, T, T)
        y = self.norm(x)
        return self.mha(y, y, attention_mask=attn_mask, training=training)

    def get_config(self):
        return {**super().get_config(), "dim": self.dim, "heads": self.heads, "dropout": self.dropout}


@keras.saving.register_keras_serializable(package="samwaad")
class MaskedMeanPool(layers.Layer):
    def call(self, x, mask):
        return ops.sum(x * mask, axis=1) / ops.maximum(ops.sum(mask, axis=1), 1.0)


def _conv_block(x, mask, dim, kernel=17, expand=2, drop=0.2, name=""):
    skip = x
    x = layers.Dense(dim * expand, activation="swish", name=f"{name}_expand")(x)
    x = layers.DepthwiseConv1D(kernel, padding="same", use_bias=False, name=f"{name}_dwconv")(x)
    x = layers.BatchNormalization(momentum=0.95, name=f"{name}_bn")(x)
    x = ECA(name=f"{name}_eca")(x, mask)
    x = layers.Dense(dim, name=f"{name}_project")(x)
    x = layers.Dropout(drop, noise_shape=(None, 1, 1), name=f"{name}_drop")(x)  # drop the whole branch
    x = layers.Add(name=f"{name}_add")([x, skip])
    return layers.Multiply(name=f"{name}_mask")([x, mask])


def _transformer_block(x, mask, dim, heads=4, expand=2, drop=0.2, name=""):
    a = MaskedAttention(dim, heads, dropout=drop, name=f"{name}_attn")(x, mask)
    x = layers.Add(name=f"{name}_add1")([x, layers.Dropout(drop, noise_shape=(None, 1, 1), name=f"{name}_drop1")(a)])
    y = layers.LayerNormalization(epsilon=1e-6, name=f"{name}_norm2")(x)
    y = layers.Dense(dim * expand, activation="swish", name=f"{name}_ff1")(y)
    y = layers.Dense(dim, name=f"{name}_ff2")(y)
    x = layers.Add(name=f"{name}_add2")([x, layers.Dropout(drop, noise_shape=(None, 1, 1), name=f"{name}_drop2")(y)])
    return layers.Multiply(name=f"{name}_mask")([x, mask])


def build_model(num_classes, max_len, feature_dim, dim=192, kernel=17, stacks=2, drop=0.2, head_drop=0.4):
    """Input (max_len, feature_dim) -> class probabilities."""
    inp = keras.Input((max_len, feature_dim), name="landmarks")
    mask = FrameMask(name="frame_mask")(inp)

    x = layers.Dense(dim, use_bias=False, name="stem")(inp)
    x = layers.BatchNormalization(momentum=0.95, name="stem_bn")(x)
    x = layers.Multiply(name="stem_mask")([x, mask])

    for s in range(stacks):
        for c in range(3):
            x = _conv_block(x, mask, dim, kernel=kernel, drop=drop, name=f"s{s}c{c}")
        x = _transformer_block(x, mask, dim, drop=drop, name=f"s{s}t")

    x = layers.Dense(dim * 2, name="top")(x)
    x = MaskedMeanPool(name="pool")(x, mask)
    x = layers.Dropout(head_drop, name="head_drop")(x)
    out = layers.Dense(num_classes, activation="softmax", name="classifier")(x)
    return keras.Model(inp, out, name="samwaad_transformer")


def build_bilstm(num_classes, max_len, feature_dim, drop=0.3):
    """Baseline with the same inputs, to compare like for like."""
    inp = keras.Input((max_len, feature_dim), name="landmarks")
    mask = FrameMask(name="frame_mask")(inp)
    x = layers.Bidirectional(layers.LSTM(128, return_sequences=True))(inp)
    x = layers.Dropout(drop)(x)
    x = layers.Bidirectional(layers.LSTM(64, return_sequences=True))(x)
    x = MaskedMeanPool(name="pool")(x, mask)
    x = layers.Dropout(drop)(x)
    out = layers.Dense(num_classes, activation="softmax", name="classifier")(x)
    return keras.Model(inp, out, name="samwaad_bilstm_v2")
