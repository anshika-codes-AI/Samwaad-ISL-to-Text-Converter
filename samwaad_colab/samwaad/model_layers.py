"""Custom Keras layers. Import from here when building or loading a model."""

import tensorflow as tf
from tensorflow.keras.layers import Layer


class AttentionLayer(Layer):
    """Additive attention over time steps: (batch, T, F) -> (batch, F)."""

    def build(self, input_shape):
        self.W = self.add_weight(
            name="attention_weight",
            shape=(input_shape[-1], 1),
            initializer="glorot_uniform",
            trainable=True,
        )
        self.b = self.add_weight(
            name="attention_bias",
            shape=(input_shape[1], 1),
            initializer="zeros",
            trainable=True,
        )
        super().build(input_shape)

    def call(self, inputs):
        score = tf.keras.backend.tanh(tf.keras.backend.dot(inputs, self.W) + self.b)
        weights = tf.keras.backend.softmax(score, axis=1)
        return tf.keras.backend.sum(inputs * weights, axis=1)


CUSTOM_OBJECTS = {"AttentionLayer": AttentionLayer}


def load_model(path):
    return tf.keras.models.load_model(path, custom_objects=CUSTOM_OBJECTS)
