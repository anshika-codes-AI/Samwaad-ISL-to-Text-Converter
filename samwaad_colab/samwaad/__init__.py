"""Shared code for the Samwaad pipeline: config, landmark extraction, model layers.

Training scripts and the backend both import from here so that the landmarks the
model is trained on are produced by exactly the same code that runs at inference.
"""

import os

os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")  # oneDNN hangs on the Transformer's first pass on this CPU
