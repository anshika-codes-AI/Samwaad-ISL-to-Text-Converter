# Legacy (v1) pipeline

The first version of Samwaad: 225 pose + hand values per frame, 32 frames, BiLSTM + Attention / GRU,
trained on the old single-folder dataset. Kept for reference and to reproduce the old numbers.
The app still serves `models/bilstm_attention/best_bilstm_attention.keras` until a v2 Transformer
model exists in `models/transformer/`.

Run from the project root (not from this folder), as modules:

```powershell
python -m legacy.v1.preprocess_landmarks   # videos -> processed_landmarks/
python -m legacy.v1.prepare_data           # -> data_arrays/
python -m legacy.v1.train_bilstm_attention # also: train_bilstm_attention_augmented, train_gru
python -m legacy.v1.evaluate               # score the old model per signer
```

| File | What it was for |
|---|---|
| `preprocess_landmarks.py` | Extract MediaPipe landmarks from each video (v1 format) |
| `prepare_data.py` | Split by signer into train/val/test arrays |
| `create_label_map.py` | Rebuild `label_map.json` from the landmark folders |
| `train_bilstm_attention.py` | The model the app serves today |
| `train_bilstm_attention_augmented.py` | Same model with augmentation (scored lower) |
| `train_gru.py` | GRU baseline |
| `evaluate.py` | Test-set report and confusion matrix |
| `metadata.csv` | Frame counts from the original 2026-06 processing run |

The old arrays, the "mixed" split and old webcam uploads were moved, not deleted, to `_old_files/`
(not in git). Delete that folder yourself once you're sure you don't need it.
