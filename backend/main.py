import json
import os
import sys
import tempfile

os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")  # oneDNN hangs on the Transformer's first pass on this CPU

import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

# Make the shared `samwaad` package importable however the server is started.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from samwaad import config  # noqa: E402
from samwaad import transformer_model  # noqa: E402,F401  (registers the Transformer's custom layers)
from samwaad.features import build_features  # noqa: E402
from samwaad.landmarks import video_to_raw, video_to_sequence  # noqa: E402
from samwaad.model_layers import load_model  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from backend.explain import explain as explain_prediction  # noqa: E402
from backend.sentence import LANGUAGES, make_sentence, provider as sentence_provider  # noqa: E402


# =========================
# Load Model and Labels
# =========================

print("Loading model:", config.MODEL_PATH)
model = load_model(config.MODEL_PATH)

# The original BiLSTM takes (32, 225) sequences; v2 models take engineered features.
IS_V2 = tuple(model.input_shape[1:]) != (config.SEQ_LEN, config.FEATURE_DIM)

# A v2 model keeps its own label map next to it (its word list can differ).
_model_labels = os.path.join(os.path.dirname(config.MODEL_PATH), "label_map.json")
label_map_path = _model_labels if IS_V2 and os.path.exists(_model_labels) else config.LABEL_MAP_PATH
with open(label_map_path, "r") as f:
    label_map = json.load(f)
print("Model type:", "v2 (Transformer features)" if IS_V2 else "v1 (BiLSTM)", "| labels:", label_map_path)

idx_to_label = {v: k for k, v in label_map.items()}

if model.output_shape[-1] != len(idx_to_label):
    raise RuntimeError(
        f"Model has {model.output_shape[-1]} outputs but label_map.json has "
        f"{len(idx_to_label)} labels. They must come from the same training run."
    )

# Ensemble: extra members saved next to the model as <name>_2.keras, <name>_3.keras, ...
models = [model]
if IS_V2:
    stem, ext = os.path.splitext(config.MODEL_PATH)
    k = 2
    while os.path.exists(f"{stem}_{k}{ext}"):
        extra = load_model(f"{stem}_{k}{ext}")
        if extra.output_shape[-1] != len(idx_to_label):
            raise RuntimeError(f"{stem}_{k}{ext} has a different number of classes than {config.MODEL_PATH}")
        models.append(extra)
        k += 1

print("Model loaded. Classes:", len(idx_to_label), "| ensemble members:", len(models))


def run_models(batch):
    """Average the ensemble's probabilities. A direct call, not model.predict():
    predict() rebuilds its graph for every new batch size (~2.5 s per model)."""
    return np.mean([np.asarray(m(batch, training=False)) for m in models], axis=0)


# Warm up once at startup so the first user doesn't wait for TensorFlow's setup
run_models(np.zeros((1, *model.input_shape[1:]), dtype=np.float32))
print("Models warmed up.")


# =========================
# FastAPI App
# =========================

app = FastAPI(title="Samwaad ISL Recognition Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def predict_from_sequence(sequence):
    batch = np.expand_dims(sequence, axis=0)
    probs = run_models(batch.astype(np.float32))[0]

    top3 = [
        {"label": idx_to_label[int(idx)], "confidence": float(probs[idx])}
        for idx in np.argsort(probs)[-3:][::-1]
    ]

    best = top3[0]
    prediction = best["label"] if best["confidence"] >= config.CONFIDENCE_THRESHOLD else "PLEASE_REPEAT"

    return {
        "prediction": prediction,
        "raw_prediction": best["label"],
        "confidence": best["confidence"],
        "top3": top3,
    }


def save_upload(file: UploadFile):
    """Write the upload to a temp file, enforcing the size limit. Returns the path."""
    suffix = os.path.splitext(file.filename or "")[1].lower() or ".webm"
    if suffix not in config.VIDEO_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {suffix}")

    size = 0
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, prefix="samwaad_") as tmp:
        try:
            while chunk := file.file.read(1024 * 1024):
                size += len(chunk)
                if size > config.MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="Video is too large")
                tmp.write(chunk)
        except Exception:
            tmp.close()
            os.remove(tmp.name)
            raise
    return tmp.name


# =========================
# Routes
# =========================

@app.get("/")
def home():
    return {
        "message": "Samwaad ISL Backend is running",
        "model": os.path.basename(config.MODEL_PATH),
        "classes": len(idx_to_label),
        "confidence_threshold": config.CONFIDENCE_THRESHOLD,
    }


@app.post("/predict-video")
def predict_video(file: UploadFile = File(...), explain: bool = True):
    # A plain (non-async) handler runs in a worker thread, so slow MediaPipe
    # processing doesn't block other requests.
    file_path = save_upload(file)

    try:
        if IS_V2:
            raw = video_to_raw(file_path)
            feat = build_features(raw)
            result = predict_from_sequence(feat)
            frames = len(raw)
            if explain:
                # Why this word: body-part and time occlusion, ensemble votes, skeleton replay
                result["explanation"] = explain_prediction(models, feat, raw, idx_to_label)
        else:
            sequence, info = video_to_sequence(file_path)
            result = predict_from_sequence(sequence)
            frames = info["frame_count"]
        return {"status": "success", "frames": frames, **result}

    except Exception as e:
        return {"status": "error", "message": str(e)}

    finally:
        # Recordings show people's faces; never keep them.
        try:
            os.remove(file_path)
        except OSError:
            pass


class SentenceRequest(BaseModel):
    words: list[str]
    language: str = "hi"  # code from GET /languages; English is always included


@app.post("/make-sentence")
def make_sentence_route(req: SentenceRequest):
    # Only words the model knows: keeps the request small and the prompt free of arbitrary text.
    words = [w.strip().upper() for w in req.words if w.strip()]
    unknown = [w for w in words if w not in label_map]
    if not words or len(words) > 30 or unknown:
        raise HTTPException(status_code=400, detail=f"Send 1-30 recognised words. Unknown: {unknown[:5]}")
    if req.language not in LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Unknown language: {req.language}")
    return {"status": "success", "words": words, **make_sentence(words, req.language)}


@app.get("/languages")
def languages():
    return {
        "provider": sentence_provider(),
        "languages": [{"code": c, "name": n, "speech": s} for c, (n, s) in LANGUAGES.items()],
    }
