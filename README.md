# Samwaad

Samwaad is an Indian Sign Language recognition project that combines MediaPipe-based landmark extraction, sequence modeling, and a React + FastAPI application. The repository includes the data-preprocessing pipeline, trained model artifacts, and a web interface for running video-based predictions.

## What’s Included

- Landmark preprocessing scripts for extracting and organizing pose and hand keypoints.
- Sequence datasets in NumPy format for training, validation, and testing.
- Trained model artifacts for BiLSTM + Attention and GRU experiments.
- A FastAPI backend that loads the BiLSTM + Attention model and exposes a video prediction endpoint.
- A Vite + React frontend for the user-facing application.

## Repository Layout

```text
Final_Samwaad/
├── extract_from_drive.py     # v2 step 1: dataset (e.g. on Drive, read-only) -> landmarks
├── extract_landmarks_v2.py   # v2 step 1, alternative: from a cleaned local copy
├── train_transformer.py      # v2 step 2: train + leave-one-signer-out evaluation
├── samwaad/                  # Shared code: config, landmarks, features, models
├── tools/                    # clean_dataset.py, pack_for_colab.py
├── notebooks/                # Colab notebook
├── backend/                  # FastAPI inference server
├── frontend/                 # React + Vite UI
├── models/                   # bilstm_attention (served today), gru, bilstm_attention_augmented,
│                             # transformer (v2, once trained)
├── label_map.json            # Labels of the served v1 model
├── legacy/                   # Old v1 scripts, kept for reference (see legacy/README.md)
├── Samwaad_Dataset/          # Old v1 video dataset (not in git)
├── processed_landmarks/      # v1 landmarks (not in git)
├── data_arrays/              # v1 train/val/test arrays (not in git)
└── _old_files/               # Unused old data moved here instead of deleted (not in git)
```

## Requirements

- Python 3.10+ recommended
- Node.js 18+ and npm
- A webcam or recorded video file for inference
- The saved model file at `models/bilstm_attention/best_bilstm_attention.keras`

## Setup

### 1. Clone and open the project

Open the `Final_Samwaad` folder in VS Code or your terminal.

### 2. Set up Python dependencies

Install the backend and machine learning dependencies from the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
pip install -r backend\requirements.txt
```

If you already use the included `mp_env` environment, you can activate that instead of creating a new virtual environment.

### 3. Install frontend dependencies

```powershell
cd frontend
npm install
```

## Running the Application

### Start the backend

From the project root:

```powershell
uvicorn backend.main:app --reload
```

The API will be available at `http://127.0.0.1:8000` by default.

### Start the frontend

From the `frontend` folder:

```powershell
npm run dev
```

Vite will print the local development URL in the terminal.

## API

### `GET /`

Returns a small health response confirming that the backend and model are available.

### `POST /predict-video`

Accepts a video file upload and returns the predicted sign label along with confidence scores.

Example response shape:

```json
{
  "status": "success",
  "frames": 84,
  "prediction": "HELLO",
  "raw_prediction": "HELLO",
  "confidence": 0.94,
  "top3": [
    { "label": "HELLO", "confidence": 0.94 },
    { "label": "THANK_YOU", "confidence": 0.03 },
    { "label": "PLEASE", "confidence": 0.01 }
  ]
}
```

If the model confidence is below the configured threshold, the backend returns `PLEASE_REPEAT` as the final prediction.

With the v2 model the response also has an `explanation` (turn it off with `?explain=false`),
shown on the Translate page as the **Why "<word>"?** panel. It is computed by occlusion, in one
batched pass per ensemble member (about 1.5 s on a laptop CPU), in [`backend/explain.py`](backend/explain.py):

- `parts`: hide the right hand, left hand, lips/face, or arms/body and measure how much the
  predicted word's probability drops (`drop`, `share`), plus what the model says without that part.
  Hiding a hand is exactly what the model sees when MediaPipe loses it, so the test stays realistic.
- `timeline`: importance of each moment of the sign (short windows of frames hidden in turn).
- `agreement`: what each ensemble member voted for.
- `skeleton`: the frames the model saw (pose, both hands, outer lips) for a replay in the app.

### `POST /make-sentence`

Turns recognised words (ISL order) into a natural sentence in English plus one Indian language:
Hindi, Bengali, Marathi, Telugu, Tamil, Gujarati, Kannada, Malayalam, Punjabi, Odia or Urdu
(`GET /languages` lists the codes). The Translate page's language menu and **Make sentence**
button call it.

```json
// request
{ "words": ["I", "WATER", "WANT"], "language": "ta" }
// response
{ "status": "success", "english": "I want water.", "translation": "எனக்கு தண்ணீர் வேண்டும்.",
  "language": "ta", "alternatives": [], "source": "gemini" }
```

Who writes the sentence (`SAMWAAD_SENTENCE_PROVIDER`, default `auto`):

| Provider | Setup | Notes |
|---|---|---|
| `gemini` | Free key from [aistudio.google.com](https://aistudio.google.com) → `$env:GEMINI_API_KEY = "..."` | Free tier; model `gemini-3.5-flash-lite` (`SAMWAAD_GEMINI_MODEL`) |
| `claude` | `ant auth login`, or `$env:ANTHROPIC_API_KEY = "..."` | Paid; model `claude-opus-5-5` (`SAMWAAD_CLAUDE_MODEL`) |
| `rules` | nothing | Offline grammar rules: English, plus Hindi word by word |

`auto` uses Gemini if `GEMINI_API_KEY` is set, else Claude if `ANTHROPIC_API_KEY` is set, else the
rules. If the AI provider fails (no internet, rate limit) the rules answer instead, so the app keeps
working. Only words from the model's label map are accepted (1-30 per request), so nothing else
reaches the AI. Code: [`backend/sentence.py`](backend/sentence.py).

## Preprocessing and Training

All paths and pipeline settings live in [`samwaad/config.py`](samwaad/config.py). Landmark
extraction lives in [`samwaad/landmarks.py`](samwaad/landmarks.py) and is shared by the
preprocessing script and the backend, so the model always sees landmarks produced the same
way in training and in the live app. Don't copy that code elsewhere; import it.

Run from the project root:

The v1 scripts now live in `legacy/v1/` and run as modules:

```powershell
python -m legacy.v1.preprocess_landmarks   # 1. videos -> processed_landmarks/<LABEL>/<video_id>.npy
python -m legacy.v1.prepare_data           # 2. split by signer -> data_arrays/
python -m legacy.v1.train_bilstm_attention # 3. train (also: train_bilstm_attention_augmented, train_gru)
python -m legacy.v1.evaluate               # 4. score the served model on the test split, per signer
```

### Dataset layout

- Each video sits in a folder named after its label: `<DATASET_DIR>/<any folders>/<LABEL>/<video>.mp4`.
  Folder names are normalised (`Thank you` -> `THANKYOU`).
- Videos are named `s<signer>_t<take>`, e.g. `s3_t2.mp4`. The signer number drives the split.
- Point the pipeline at another dataset without editing code:
  `$env:SAMWAAD_DATASET_DIR = "D:\new_dataset"` (see `config.py` for the other overrides).

### Splits

`SPLIT_MODE = "signer"` (default) holds out whole signers (`VAL_SIGNERS`, `TEST_SIGNERS` in
`config.py`). This measures accuracy on people the model has never seen, which is what real
users are. `--split-mode take` rebuilds the old "mixed" split, where every signer is also in
training; use it only to reproduce old numbers.

| Model | Split | Test accuracy | Top-3 |
|---|---|---|---|
| BiLSTM + Attention (served) | take (seen signers) | 79.3% | 94.6% |
| BiLSTM + Attention, augmented | take (seen signers) | 64.1% | 89.1% |

The current models were trained on the take split, so they have no honest unseen-signer score yet.

### Changing the label set

`prepare_data` refuses labels missing from `label_map.json`. For a new set of words, run
`python -m legacy.v1.prepare_data --rebuild-label-map` and retrain; the backend checks at startup that
the model and label map have the same number of classes.

## V2: multi-signer dataset + Transformer (recommended)

The v2 pipeline trains a 1D-CNN + Transformer on rich landmark features and measures it on
signers it has never seen. Run from the project root with the `mp_env` Python.

**Easiest: all on Colab, straight from Google Drive (nothing downloaded, dataset only read):**

```powershell
python tools/pack_for_colab.py   # code only -> samwaad_colab.zip (~20 KB); upload it to My Drive
```

Then open `notebooks/samwaad_colab.ipynb` in Colab. Part A (CPU runtime) extracts landmarks from
`Samwaad_Dataset` into `My Drive/samwaad_work/landmarks_v2/` (resumable; `--shard 1/2` and `2/2`
split it over two sessions). Part B (T4 GPU) trains and saves to
`My Drive/samwaad_work/models/transformer/`. Copy those files into `models/transformer/` here.

- Every video is used for training, duplicates included: a duplicate is extracted once and its
  landmarks copied under its own name. `_groups.csv` records which files share content, and the
  leave-one-signer-out evaluation never trains on a copy of a test video.
- The final model is an ensemble of 3 Transformers (`samwaad_transformer.keras`, `_2`, `_3`);
  the backend loads every member it finds and averages them.
- `python tools/check_counts.py --src ... --out ... --expected 15` lists words that don't have
  15 videos per signer (read-only).

**Or locally, from a downloaded copy:**

```powershell
# 0. Download the Drive folder (one sub-folder per signer), unzip it, then clean it:
#    removes duplicate uploads by content, fixes folder names (e.g. LANGAUGE -> LANGUAGE),
#    and writes Samwaad_Dataset_v2/<LABEL>/s<signer>_t<take>.mp4
python tools/clean_dataset.py --src "D:\Downloads\Samwaad_Dataset"

# 1. Extract landmarks on several cores. Resumable: run it again to continue.
python extract_landmarks_v2.py --limit 50        # trial run first: check speed and failures
python extract_landmarks_v2.py                   # then everything

# 2. Train. On a laptop CPU the full run takes 1-2 days, so train on Colab's free GPU:
python tools/pack_for_colab.py      # landmarks + code -> samwaad_colab.zip (no videos)
#    upload samwaad_colab.zip to My Drive, open notebooks/train_on_colab.ipynb in Colab,
#    choose a T4 GPU, run the cells, then unzip the results into models/transformer/

#    Or locally (same script the notebook runs):
python train_transformer.py --epochs 3 --limit-labels 10 --folds 1   # 2-minute smoke test
python train_transformer.py                                           # full run
python train_transformer.py --arch bilstm                             # baseline, same inputs
```

Timing on this laptop (8-core CPU, no GPU): landmark extraction is about 10 s per clip with
6 workers, so roughly 16 hours for 6,000 clips (it's resumable: run it overnight in parts).
Training is about 2.8 s per batch of 64 on the CPU, which is why Colab is recommended.

Outputs:

- `reports/dataset_v2_counts.csv`, `dataset_v2_duplicates.csv`: clips per word and signer, and what was skipped.
- `landmarks_v2/extraction_report.csv`: failures and clips where hands were rarely detected.
- `models/transformer/cv_report.json`: accuracy on each unseen signer, and the hardest words.
- `models/transformer/samwaad_transformer.keras` + `label_map.json`: the model for the app.

Once `samwaad_transformer.keras` exists the backend serves it automatically (it detects the model
type and builds matching inputs). Set `SAMWAAD_MODEL_PATH` to pick a specific model instead.

The number that matters is the **mean unseen-signer accuracy** in `cv_report.json`: it is what a
new user can expect. Note that the old dataset's signer 3 has identical take 1 and take 2 videos
for every word, which is why the old model's validation accuracy looked like 100%.

## Notes

- The backend serves `config.MODEL_PATH` (`models/bilstm_attention/best_bilstm_attention.keras`).
  Training writes to the same path, so retraining replaces the served model.
- MediaPipe settings (`HOLISTIC_SETTINGS`) apply to both preprocessing and inference. If you
  change them, re-run preprocessing and retrain.
- Video rotation metadata is always applied (the original test videos are stored rotated 270°).
- Uploaded recordings are deleted right after prediction. Uploads are limited to 50 MB and
  video file types, and only the origins in `SAMWAAD_CORS_ORIGINS` (default: the Vite dev
  server) may call the API.

## Troubleshooting

- If the backend fails to start, check that TensorFlow, MediaPipe, and OpenCV installed correctly for your Python environment.
- If prediction requests fail, confirm that the uploaded file is a supported video format and that the model artifact exists at the expected path.
- If the frontend cannot reach the backend, verify the API URL used by the UI and confirm that CORS is enabled on the FastAPI server.
