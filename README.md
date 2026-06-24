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
Final_Samwaad_preprocessing/
├── backend/                  # FastAPI inference server
├── frontend/                 # React + Vite UI
├── models/                   # Saved model artifacts
├── models_augmented/         # Augmented training artifacts
├── processed_landmarks/      # Landmark sequences organized by split and label
├── processed_mixed/          # Mixed split used for sequence training
├── Samwaad_Dataset/          # Source video dataset
├── *.py                      # Preprocessing, training, and evaluation scripts
├── label_map.json            # Label-to-index mapping used by training and inference
├── X_*.npy / y_*.npy         # Prepared training, validation, and test arrays
└── metadata.csv              # Processing metadata for the dataset
```

## Requirements

- Python 3.10+ recommended
- Node.js 18+ and npm
- A webcam or recorded video file for inference
- The saved model file at `models/bilstm_attention/best_bilstm_attention.keras`

## Setup

### 1. Clone and open the project

Open the `Final_Samwaad_preprocessing` folder in VS Code or your terminal.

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

## Preprocessing and Training

The repository includes scripts for the full data pipeline:

- `preprocess_landmarks.py` extracts MediaPipe landmarks from source videos.
- `create_label_map.py` builds `label_map.json` from the processed training folders.
- `prepare_data.py` converts processed landmarks into NumPy arrays.
- `create_mixed_split.py` and `count_npy.py` help reorganize and inspect the processed dataset.
- `train_bilstm_attention.py` trains the main sequence model.
- `train_bilstm_attention_augmented.py` trains the augmented BiLSTM + Attention variant.
- `train_gru.py` trains the GRU baseline.
- `evaluate_bilstm_attention.py` runs evaluation for the BiLSTM + Attention model.
- `verify_npy.py`, `check_labels.py`, and `fix_label_names.py` support dataset validation and cleanup.

## Notes

- The backend currently loads the BiLSTM + Attention model from a fixed path in `models/bilstm_attention/best_bilstm_attention.keras`.
- The label mapping is read from `label_map.json`, so keep that file in sync with the trained model.
- The backend expects video input to be processed into a `(32, 225)` landmark sequence internally.

## Troubleshooting

- If the backend fails to start, check that TensorFlow, MediaPipe, and OpenCV installed correctly for your Python environment.
- If prediction requests fail, confirm that the uploaded file is a supported video format and that the model artifact exists at the expected path.
- If the frontend cannot reach the backend, verify the API URL used by the UI and confirm that CORS is enabled on the FastAPI server.
