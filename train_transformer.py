"""Step 2 (v2): train the 1D-CNN + Transformer and measure it honestly.

1. Leave-one-signer-out: for each signer, train on everyone else and test on them.
   The average is the accuracy a NEW person can expect. (Nothing about the held-out
   signer is used for training or for picking the model: training runs a fixed number
   of epochs with a cosine schedule, no early stopping.)
   Copies of the same video (see _groups.csv) never end up on both sides of a split.
2. Final model: an ensemble of 3 models (different seeds) trained on all signers, for the app.
   Every video is used, duplicates included.

    python train_transformer.py                    # full: 5 folds + final model
    python train_transformer.py --skip-cv          # only the final model
    python train_transformer.py --folds 1          # cross-validate on one signer only
    python train_transformer.py --arch bilstm      # baseline with the same inputs
    python train_transformer.py --epochs 3 --limit-labels 10   # quick smoke test

Outputs in models/transformer/ (or models/bilstm_v2/): model .keras, label_map.json,
cv_report.json, per-fold confusion data.
"""

import argparse
import json
import os
import re
import time

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")  # oneDNN hangs on the Transformer's first pass on this CPU

import numpy as np  # noqa: E402
import keras  # noqa: E402

from samwaad import config  # noqa: E402
from samwaad.features import FEATURE_DIM, augment, build_features  # noqa: E402
from samwaad.transformer_model import build_bilstm, build_model  # noqa: E402

ID_RE = re.compile(r"^s(\d+)_t(\d+)$", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

def load_dataset(root, limit_labels=0):
    labels = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)))
    if limit_labels:
        labels = labels[:limit_labels]
    samples = []
    for li, label in enumerate(labels):
        folder = os.path.join(root, label)
        for name in sorted(os.listdir(folder)):
            m = ID_RE.match(os.path.splitext(name)[0])
            if not name.endswith(".npy") or not m or name.endswith(".tmp.npy"):
                continue
            raw = np.load(os.path.join(folder, name)).astype(np.float32)
            if len(raw) < 4:
                continue
            samples.append({"raw": raw, "y": li, "signer": int(m.group(1)), "id": f"{label}/{name[:-4]}"})

    # Files that are copies of the same video share a group (written by extract_from_drive.py).
    groups = {}
    gpath = os.path.join(root, "_groups.csv")
    if os.path.exists(gpath):
        import csv
        with open(gpath, encoding="utf-8") as f:
            groups = {r["file"]: r["group"] for r in csv.DictReader(f)}
    for s in samples:
        s["group"] = groups.get(s["id"], s["id"])
    return labels, samples


class Batches(keras.utils.PyDataset):
    """Builds features on the fly; training batches are freshly augmented every epoch."""

    def __init__(self, samples, num_classes, batch_size=64, train=False, seed=0, **kwargs):
        super().__init__(**kwargs)
        self.samples, self.n, self.bs, self.train = samples, num_classes, batch_size, train
        self.seed, self.epoch = seed, 0
        self.rng = np.random.default_rng(seed)  # shuffling only (main thread)
        self.order = np.arange(len(samples))
        self.on_epoch_end()
        if not train:  # fixed inputs: compute once
            self.cache = np.stack([build_features(s["raw"]) for s in samples]) if samples else None

    def __len__(self):
        return int(np.ceil(len(self.samples) / self.bs))

    def on_epoch_end(self):
        if self.train:
            self.epoch += 1
            self.rng.shuffle(self.order)

    def __getitem__(self, i):
        idx = self.order[i * self.bs:(i + 1) * self.bs]
        if self.train:
            # One generator per batch: thread-safe with workers, and reproducible.
            rng = np.random.default_rng((self.seed, self.epoch, i))
            x = np.stack([build_features(augment(self.samples[j]["raw"], rng)) for j in idx])
        else:
            x = self.cache[idx]
        y = keras.utils.to_categorical([self.samples[j]["y"] for j in idx], self.n)
        return x, y


# ---------------------------------------------------------------------------
# Training
# ---------------------------------------------------------------------------

def make_model(arch, num_classes, steps, epochs, lr):
    model = (build_model if arch == "transformer" else build_bilstm)(num_classes, config.MAX_LEN, FEATURE_DIM)
    total = steps * epochs
    warm = max(1, int(total * 0.05))
    schedule = keras.optimizers.schedules.CosineDecay(
        initial_learning_rate=lr / 20, decay_steps=total - warm, alpha=0.02,
        warmup_target=lr, warmup_steps=warm,
    )
    model.compile(
        optimizer=keras.optimizers.AdamW(learning_rate=schedule, weight_decay=0.01, clipnorm=1.0),
        loss=keras.losses.CategoricalCrossentropy(label_smoothing=0.1),
        metrics=["accuracy", keras.metrics.TopKCategoricalAccuracy(k=3, name="top3")],
    )
    return model


def train(arch, train_s, n_classes, epochs, batch, lr, seed, workers):
    keras.utils.set_random_seed(seed)
    gen = Batches(train_s, n_classes, batch, train=True, seed=seed, workers=workers, use_multiprocessing=False)
    model = make_model(arch, n_classes, len(gen), epochs, lr)
    model.fit(gen, epochs=epochs, verbose=2)
    return model


def evaluate(model, test_s, n_classes):
    gen = Batches(test_s, n_classes, 256, train=False)
    probs = model.predict(gen, verbose=0)
    y = np.array([s["y"] for s in test_s])
    top1 = float((probs.argmax(1) == y).mean())
    top3 = float(np.mean([y[i] in np.argsort(probs[i])[-3:] for i in range(len(y))]))
    return top1, top3, probs, y


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--arch", choices=["transformer", "bilstm"], default="transformer")
    p.add_argument("--epochs", type=int, default=120)
    p.add_argument("--batch", type=int, default=64)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--folds", type=int, default=0, help="cross-validate on only the first N signers (0 = all)")
    p.add_argument("--skip-cv", action="store_true")
    p.add_argument("--skip-final", action="store_true")
    p.add_argument("--ensemble", type=int, default=3, help="final models with different seeds (the app averages them)")
    p.add_argument("--limit-labels", type=int, default=0, help="use only the first N labels (smoke tests)")
    p.add_argument("--workers", type=int, default=4, help="threads building augmented batches")
    args = p.parse_args()

    out_dir = config.TRANSFORMER_DIR if args.arch == "transformer" else os.path.join(config.ROOT, "models", "bilstm_v2")
    os.makedirs(out_dir, exist_ok=True)

    t0 = time.time()
    labels, samples = load_dataset(config.LANDMARKS_V2_DIR, args.limit_labels)
    if not samples:
        raise SystemExit(f"No landmark files in {config.LANDMARKS_V2_DIR}. Run extract_landmarks_v2.py first.")
    signers = sorted({s["signer"] for s in samples})
    n = len(labels)
    print(f"{len(samples)} clips, {n} labels, signers {signers}  (loaded in {time.time() - t0:.0f}s)")

    with open(os.path.join(out_dir, "label_map.json"), "w") as f:
        json.dump({l: i for i, l in enumerate(labels)}, f, indent=2)

    report = {"arch": args.arch, "epochs": args.epochs, "labels": n, "clips": len(samples), "folds": []}

    # Resume: keep folds already finished with the same settings (e.g. after a Colab disconnect).
    report_path = os.path.join(out_dir, "cv_report.json")
    if os.path.exists(report_path):
        with open(report_path) as f:
            old = json.load(f)
        if all(old.get(k) == report[k] for k in ("arch", "epochs", "labels", "clips")):
            report["folds"] = old.get("folds", [])

    if not args.skip_cv and len(signers) > 1:
        fold_signers = signers[: args.folds] if args.folds else signers
        finished = {f["test_signer"] for f in report["folds"]}
        report["folds"] = [f for f in report["folds"] if f["test_signer"] in fold_signers]
        for s in fold_signers:
            if s in finished:
                print(f"\n=== Fold s{s}: already done (top-1 "
                      f"{next(f['top1'] for f in report['folds'] if f['test_signer'] == s):.3f}), skipping ===")
                continue
            te = [x for x in samples if x["signer"] == s]
            test_groups = {x["group"] for x in te}
            # Never train on a copy of a test video (e.g. the same file uploaded under two signers)
            tr = [x for x in samples if x["signer"] != s and x["group"] not in test_groups]
            leaked = sum(1 for x in samples if x["signer"] != s and x["group"] in test_groups)
            print(f"\n=== Fold: test on signer s{s} ({len(te)} clips), train on {len(tr)} clips"
                  f"{f'; {leaked} copies of test videos left out of training' if leaked else ''} ===")
            t = time.time()
            model = train(args.arch, tr, n, args.epochs, args.batch, args.lr, args.seed, args.workers)
            top1, top3, probs, y = evaluate(model, te, n)
            per_class = {labels[c]: float((probs.argmax(1)[y == c] == c).mean()) for c in np.unique(y)}
            worst = sorted(per_class.items(), key=lambda kv: kv[1])[:10]
            print(f"s{s}: top-1 {top1:.3f}  top-3 {top3:.3f}  ({(time.time() - t) / 60:.1f} min)")
            print("  hardest words:", ", ".join(f"{w} {a:.0%}" for w, a in worst))
            report["folds"].append({"test_signer": s, "clips": len(te), "top1": top1, "top3": top3,
                                    "per_class": per_class})
            np.savez_compressed(os.path.join(out_dir, f"cv_s{s}_predictions.npz"), probs=probs, y=y,
                                ids=np.array([x["id"] for x in te]))
            with open(os.path.join(out_dir, "cv_report.json"), "w") as f:
                json.dump(report, f, indent=2)
            keras.backend.clear_session()

        t1 = [f["top1"] for f in report["folds"]]
        t3 = [f["top3"] for f in report["folds"]]
        report["mean_top1"], report["std_top1"] = float(np.mean(t1)), float(np.std(t1))
        report["mean_top3"] = float(np.mean(t3))
        with open(os.path.join(out_dir, "cv_report.json"), "w") as f:
            json.dump(report, f, indent=2)
        print(f"\nUnseen-signer accuracy: top-1 {report['mean_top1']:.3f} ± {report['std_top1']:.3f}, "
              f"top-3 {report['mean_top3']:.3f}")

    if not args.skip_final:
        # An ensemble of models trained with different seeds; the app averages their outputs.
        # Resumable: members already saved are kept.
        for k in range(args.ensemble):
            path = os.path.join(out_dir, f"samwaad_{args.arch}.keras" if k == 0 else f"samwaad_{args.arch}_{k + 1}.keras")
            if os.path.exists(path):
                print(f"\n=== Final model {k + 1}/{args.ensemble}: already saved ({os.path.basename(path)}) ===")
                continue
            print(f"\n=== Final model {k + 1}/{args.ensemble} on all {len(samples)} clips ===")
            model = train(args.arch, samples, n, args.epochs, args.batch, args.lr, args.seed + 1000 * k, args.workers)
            model.save(path + ".tmp.keras")
            os.replace(path + ".tmp.keras", path)
            print("Saved:", path)
            keras.backend.clear_session()

    print(f"\nTotal time {(time.time() - t0) / 60:.1f} min. Report: {os.path.join(out_dir, 'cv_report.json')}")


if __name__ == "__main__":
    main()
