"""Huấn luyện R3D-18 nhận diện bài tập từ hình video, chia dữ liệu theo video gốc.

    python scripts/train_video_classifier.py --videos <thư mục 22 bài> --output <thư mục>

Fold 0 của tập dev chọn số epoch; mô hình cuối học lại trên toàn bộ dev rồi chấm test một lần.
Script không phụ thuộc phần còn lại của repo để chạy được trên Kaggle.
"""

import argparse
import csv
import json
import platform
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch
import torchvision
from numpy.typing import NDArray
from sklearn.metrics import f1_score
from torchvision.models.video import R3D_18_Weights, r3d_18

Array = NDArray[Any]
MANIFEST = Path(__file__).parent / "../../../data/manifests/exercise-classifier-split.csv"
FRAMES, SIZE, CROP = 16, 128, 112
MEAN, STD = (0.43216, 0.394666, 0.37645), (0.22803, 0.22145, 0.216989)
BATCH, LEARNING_RATE, WEIGHT_DECAY = 8, 1e-4, 1e-2


def load_clip(path: Path) -> Array:
    """16 frame cách đều trong cả video, RGB; video ngắn lặp lại frame cuối."""
    capture = cv2.VideoCapture(str(path))
    total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    wanted = set(np.linspace(0, max(total - 1, 0), FRAMES).astype(int).tolist())
    frames: list[Array] = []
    for index in range(total):
        if not capture.grab():
            break
        if index in wanted:
            ok, frame = capture.retrieve()
            if ok:
                frames.append(cv2.cvtColor(cv2.resize(frame, (SIZE, SIZE)), cv2.COLOR_BGR2RGB))
    capture.release()
    if not frames:
        raise ValueError(f"cannot read {path}")
    return np.stack(frames + [frames[-1]] * (FRAMES - len(frames)))


def read_manifest(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    sides: dict[str, set[tuple[str, str]]] = {}
    for row in rows:
        sides.setdefault(row["source_group"], set()).add((row["split"], row["cv_fold"]))
    if any(len(side) > 1 for side in sides.values()):
        raise ValueError("a source group crosses splits")
    return rows


def to_batch(clips: Array, rng: np.random.Generator | None, device: str) -> torch.Tensor:
    """Cắt 112x112 và chuẩn hóa; có rng thì cắt và lật ngẫu nhiên."""
    cropped = []
    for clip in clips:
        top, left = rng.integers(0, SIZE - CROP + 1, 2) if rng else [(SIZE - CROP) // 2] * 2
        part = clip[:, top : top + CROP, left : left + CROP]
        cropped.append(part[:, :, ::-1] if rng and rng.random() < 0.5 else part)
    tensor = torch.from_numpy(np.stack(cropped)).to(device).permute(0, 4, 1, 2, 3).float() / 255
    mean, std = (torch.tensor(v, device=device).view(1, 3, 1, 1, 1) for v in (MEAN, STD))
    return (tensor - mean) / std


def predict(model: torch.nn.Module, clips: Array, device: str) -> Array:
    model.eval()
    parts = []
    with torch.no_grad(), torch.autocast(device, torch.float16, enabled=device == "cuda"):
        for start in range(0, len(clips), BATCH):
            logits = model(to_batch(clips[start : start + BATCH], None, device))
            parts.append(logits.float().softmax(1).cpu().numpy())
    return np.concatenate(parts)


def macro_f1(y: Array, probability: Array) -> float:
    predicted = probability.argmax(1)
    return float(f1_score(y, predicted, labels=np.unique(y), average="macro", zero_division=0))


def train(
    x: Array, y: Array, classes: int, epochs: int, seed: int, device: str, val: Any = None
) -> tuple[torch.nn.Module, list[dict[str, float]]]:
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = r3d_18(weights=R3D_18_Weights.DEFAULT)
    model.fc = torch.nn.Linear(model.fc.in_features, classes)
    model = model.to(device)
    optimizer = torch.optim.AdamW(model.parameters(), LEARNING_RATE, weight_decay=WEIGHT_DECAY)
    scaler = torch.amp.GradScaler(device, enabled=device == "cuda")
    history = []
    for epoch in range(1, epochs + 1):
        started, total = time.monotonic(), 0.0
        model.train()
        order = rng.permutation(len(y))
        batches = [order[i : i + BATCH] for i in range(0, len(order), BATCH)]
        for batch in batches:
            optimizer.zero_grad()
            with torch.autocast(device, torch.float16, enabled=device == "cuda"):
                logits = model(to_batch(x[batch], rng, device))
                loss = torch.nn.functional.cross_entropy(
                    logits, torch.from_numpy(y[batch]).to(device)
                )
            torch.autograd.backward(scaler.scale(loss))
            scaler.step(optimizer)
            scaler.update()
            total += loss.item()
        entry = {"epoch": epoch, "loss": total / len(batches)}
        if val is not None:
            probability = predict(model, val[0], device)
            entry["val_accuracy"] = float((probability.argmax(1) == val[1]).mean())
            entry["val_macro_f1"] = macro_f1(val[1], probability)
        history.append(entry)
        print({k: round(v, 3) for k, v in entry.items()}, f"{time.monotonic() - started:.0f}s")
        sys.stdout.flush()
    return model, history


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--videos", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    rows = read_manifest(args.manifest)
    names, y = np.unique([r["exercise"] for r in rows], return_inverse=True)
    split = np.array([r["split"] for r in rows])
    fold = np.array([r["cv_fold"] for r in rows])
    with ThreadPoolExecutor(args.workers) as pool:
        x = np.stack(list(pool.map(load_clip, [args.videos / r["path"] for r in rows])))
    print("clips", x.shape, flush=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    val, fit, dev = fold == "0", (split == "dev") & (fold != "0"), split == "dev"
    _, selection = train(
        x[fit], y[fit], len(names), args.epochs, args.seed, device, (x[val], y[val])
    )
    best = max(selection, key=lambda entry: entry["val_macro_f1"])
    epochs = int(best["epoch"])
    print("selected epochs", epochs, flush=True)
    model, final = train(x[dev], y[dev], len(names), epochs, args.seed, device)

    test = np.flatnonzero(split == "test")
    probability = predict(model, x[test], device)
    args.output.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), args.output / "best.pt")
    report = {
        "model": "r3d_18 (Kinetics-400 weights)",
        "seed": args.seed,
        "config": {
            "frames": FRAMES,
            "size": SIZE,
            "crop": CROP,
            "batch": BATCH,
            "learning_rate": LEARNING_RATE,
            "weight_decay": WEIGHT_DECAY,
            "max_epochs": args.epochs,
        },
        "videos": {"fit": int(fit.sum()), "val": int(val.sum()), "dev": int(dev.sum())},
        "selection": selection,
        "selected_epochs": epochs,
        "final": final,
        "classes": names.tolist(),
        "test_paths": [rows[i]["path"] for i in test],
        "test_probability": probability.round(5).tolist(),
        "versions": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "opencv": cv2.__version__,
            "numpy": np.__version__,
        },
        "device": torch.cuda.get_device_name() if device == "cuda" else "cpu",
    }
    text = json.dumps(report, ensure_ascii=False, indent=1) + "\n"
    (args.output / "report.json").write_text(text, encoding="utf-8")
    print("saved", args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
