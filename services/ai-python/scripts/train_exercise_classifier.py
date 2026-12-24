"""Huấn luyện mô hình nhận diện bài tập từ chuỗi khung xương.

    python scripts/extract_pose_sequences.py          # chạy trước
    python scripts/train_exercise_classifier.py

Clip có hình nền giống nhau được coi là cùng video gốc và luôn nằm cùng một phía khi chia dữ liệu.
Mô hình được chọn bằng cross-validation trên tập dev; tập test chỉ chấm một lần cho mô hình đã chọn.
"""

import argparse
import csv
import json
import platform
import sys
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import torch
from numpy.typing import NDArray
from scipy.sparse.csgraph import connected_components
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

Array = NDArray[Any]
BASE = Path(__file__).parents[1] / "data" / "processed" / "exercise_classifier"
MANIFEST = Path(__file__).parents[3] / "data" / "manifests" / "exercise-classifier-split.csv"
SAME_SOURCE = 0.80  # tương quan ảnh thu nhỏ; chọn bằng mắt trước khi train
WINDOW, STRIDE, MIN_FRAMES = 30, 15, 8  # frame ở 10 FPS
MIN_DETECTED = 0.5

# Vai, khuỷu, cổ tay, hông, gối, cổ chân: trái rồi phải.
JOINTS = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]
SWAP = [1, 0, 3, 2, 5, 4, 7, 6, 9, 8, 11, 10]
ANGLES = [(0, 2, 4), (1, 3, 5), (6, 0, 2), (7, 1, 3), (0, 6, 8), (1, 7, 9), (6, 8, 10), (7, 9, 11)]


@dataclass
class Windows:
    frames: Array  # [cửa sổ, WINDOW, kênh]
    stats: Array  # [cửa sổ, đặc trưng]
    video: Array  # chỉ số video của từng cửa sổ


def source_groups(thumbs: Array) -> Array:
    """Gộp các video có ít nhất một cặp ảnh thu nhỏ gần như trùng nhau."""
    count, per_video = thumbs.shape[:2]
    flat = thumbs.reshape(count * per_video, -1).astype(np.float32)
    flat -= flat.mean(axis=1, keepdims=True)
    flat /= np.linalg.norm(flat, axis=1, keepdims=True) + 1e-6
    similarity = (flat @ flat.T).reshape(count, per_video, count, per_video).max(axis=(1, 3))
    groups: Array = np.asarray(connected_components(similarity > SAME_SOURCE)[1])
    return groups


def fill_missing(values: Array) -> Array:
    """Nội suy tuyến tính theo thời gian cho frame không thấy người."""
    flat = values.reshape(len(values), -1).astype(np.float64)
    good = np.isfinite(flat[:, 0])
    index = np.arange(len(flat))
    filled = np.stack([np.interp(index, index[good], column[good]) for column in flat.T], axis=1)
    result: Array = filled.reshape(values.shape)
    return result


def frame_channels(image: Array, world: Array, mirror: bool) -> Array:
    """Đặc trưng mỗi frame, không phụ thuộc vị trí và cỡ người; mirror đổi trái phải."""
    points, space = image[:, JOINTS], world[:, JOINTS]
    if mirror:
        points, space = points[:, SWAP], space[:, SWAP]
    xy, visibility = points[..., :2], points[..., 3]
    hip, shoulder = xy[:, 6:8].mean(axis=1), xy[:, 0:2].mean(axis=1)
    trunk = shoulder - hip
    length = np.linalg.norm(trunk, axis=1)
    # Thân chếch về phía camera trông rất ngắn, nên dùng thêm cỡ người theo chiều cao khung xương.
    size = max(float(np.median(length)), 0.2 * float(np.median(np.ptp(xy, axis=1).max(axis=1))), 1)
    relative = (xy - hip[:, None]) / size
    nose = (image[:, 0, :2] - hip) / size
    direction = trunk / np.maximum(length, 1e-6)[:, None]
    if mirror:
        flip = np.array([-1.0, 1.0])
        relative, nose, direction = relative * flip, nose * flip, direction * flip
    angles = []
    for a, b, c in ANGLES:
        u, v = space[:, a] - space[:, b], space[:, c] - space[:, b]
        norm = np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1)
        angles.append(np.arccos(np.clip((u * v).sum(axis=1) / np.maximum(norm, 1e-9), -1, 1)))
    parts = [relative.reshape(len(xy), -1), nose, direction, np.stack(angles, axis=1), visibility]
    result: Array = np.clip(np.concatenate(parts, axis=1), -10, 10)
    return result


def summarize(channels: Array) -> Array:
    low, high = np.percentile(channels, [10, 90], axis=0)
    speed = np.abs(np.diff(channels, axis=0)).mean(axis=0)
    return np.concatenate([channels.mean(axis=0), channels.std(axis=0), low, high, speed])


def make_windows(images: list[Array], worlds: list[Array], mirror: bool) -> Windows:
    frames, stats, video = [], [], []
    for index, (image, world) in enumerate(zip(images, worlds, strict=True)):
        for start in range(0, max(len(image) - WINDOW, 0) + 1, STRIDE):
            part = image[start : start + WINDOW]
            detected = np.isfinite(part[:, 0, 0])
            if len(part) < MIN_FRAMES or detected.mean() < MIN_DETECTED:
                continue
            channels = frame_channels(
                fill_missing(part), fill_missing(world[start : start + WINDOW]), mirror
            )
            stats.append(summarize(channels))
            # Clip ngắn được lặp lại cho đủ cửa sổ.
            frames.append(np.resize(channels, (WINDOW, channels.shape[1])))
            video.append(index)
    return Windows(np.stack(frames).astype(np.float32), np.stack(stats), np.array(video))


class TemporalCnn:
    """CNN 1D nhỏ trên chuỗi đặc trưng; giao diện giống scikit-learn."""

    def __init__(self, classes: int, seed: int, epochs: int = 40) -> None:
        self.classes, self.seed, self.epochs = classes, seed, epochs
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

    def fit(self, x: Array, y: Array, weight: Array) -> "TemporalCnn":
        torch.manual_seed(self.seed)
        self.mean, self.std = x.mean(axis=(0, 1)), x.std(axis=(0, 1)) + 1e-3
        nn = torch.nn
        self.net = nn.Sequential(
            nn.Conv1d(x.shape[2], 96, 5, padding=2),
            nn.BatchNorm1d(96),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Conv1d(96, 96, 5, padding=2),
            nn.BatchNorm1d(96),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(1),
            nn.Flatten(),
            nn.Dropout(0.5),
            nn.Linear(96, self.classes),
        ).to(self.device)
        data, target = self._tensor(x), torch.tensor(y, device=self.device)
        weights = torch.tensor(weight, dtype=torch.float32, device=self.device)
        optimizer = torch.optim.AdamW(self.net.parameters(), 2e-3, weight_decay=1e-2)
        steps = self.epochs * (len(data) // 64 + 1)
        schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, 4e-3, total_steps=steps)
        self.net.train()
        for _ in range(self.epochs):
            order = torch.randperm(len(data), device=self.device)
            for start in range(0, len(order), 64):
                batch = order[start : start + 64]
                if len(batch) > 1:
                    noisy = data[batch] + 0.1 * torch.randn_like(data[batch])
                    loss = nn.functional.cross_entropy(
                        self.net(noisy), target[batch], reduction="none", label_smoothing=0.1
                    )
                    optimizer.zero_grad()
                    torch.autograd.backward((loss * weights[batch]).mean())
                    optimizer.step()
                schedule.step()
        return self

    def _tensor(self, x: Array) -> torch.Tensor:
        scaled = ((x - self.mean) / self.std).astype(np.float32)
        return torch.tensor(scaled, device=self.device).transpose(1, 2)

    def predict_proba(self, x: Array) -> Array:
        self.net.eval()
        with torch.no_grad():
            result: Array = self.net(self._tensor(x)).softmax(dim=1).cpu().numpy()
        return result


def model_factories(classes: int, seed: int) -> dict[str, Callable[[], Any]]:
    return {
        "majority": lambda: DummyClassifier(strategy="most_frequent"),
        "logistic_regression": lambda: make_pipeline(
            StandardScaler(), LogisticRegression(alpha=100, max_iter=500)
        ),
        "extra_trees": lambda: ExtraTreesClassifier(
            500, min_samples_leaf=2, max_features=0.1, n_jobs=8, random_state=seed
        ),
        "temporal_cnn": lambda: TemporalCnn(classes, seed),
    }


def fit_model(name: str, model: Any, sides: list[Windows], y: Array, train: Array) -> Any:
    """Mỗi video, rồi mỗi bài tập, có tổng trọng số bằng nhau."""
    x_parts, y_parts, w_parts = [], [], []
    per_class = np.bincount(y[train], minlength=y.max() + 1)
    for side in sides:
        rows = np.isin(side.video, train)
        owner = side.video[rows]
        per_video = np.bincount(owner, minlength=len(y))
        x_parts.append((side.frames if name == "temporal_cnn" else side.stats)[rows])
        y_parts.append(y[owner])
        w_parts.append(1 / per_video[owner] / per_class[y[owner]])
    x, target, weight = (np.concatenate(p) for p in (x_parts, y_parts, w_parts))
    weight = weight / weight.mean()
    if name == "majority":
        return model.fit(train[:, None], y[train])
    if name == "logistic_regression":
        return model.fit(x, target, logisticregression__sample_weight=weight)
    return model.fit(x, target, weight)


def predict_videos(name: str, model: Any, windows: Windows, videos: Array, classes: int) -> Array:
    """Trung bình xác suất các cửa sổ; video không đủ khung xương có toàn số 0."""
    result = np.zeros((len(videos), classes))
    for row, index in enumerate(videos):
        mask = windows.video == index
        if mask.any():
            x = (windows.frames if name == "temporal_cnn" else windows.stats)[mask]
            result[row] = model.predict_proba(x).mean(axis=0)
    return result


def score(y: Array, probability: Array) -> dict[str, float]:
    """Video không đánh giá được (nhãn -1) bị tính là sai."""
    answered = probability.sum(axis=1) > 0
    predicted = np.where(answered, probability.argmax(axis=1), -1)
    top3 = (np.argsort(-probability, axis=1)[:, :3] == y[:, None]).any(axis=1) & answered
    labels = np.unique(y)
    return {
        "accuracy": float(accuracy_score(y, predicted)),
        "macro_f1": float(f1_score(y, predicted, labels=labels, average="macro", zero_division=0)),
        "top3_accuracy": float(top3.mean()),
        "coverage": float(answered.mean()),
    }


def bootstrap(y: Array, probability: Array, groups: Array, seed: int) -> dict[str, list[float]]:
    """Khoảng 95%, lấy mẫu lại theo nhóm video gốc."""
    rng = np.random.default_rng(seed)
    members = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    runs = []
    for _ in range(1000):
        rows = np.concatenate([members[i] for i in rng.integers(0, len(members), len(members))])
        runs.append(score(y[rows], probability[rows]))
    return {
        key: [float(v) for v in np.percentile([r[key] for r in runs], [2.5, 97.5])]
        for key in ("accuracy", "macro_f1")
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    files = sorted((BASE / "sequences").glob("*.npz"))
    if not files:
        print("error: run scripts/extract_pose_sequences.py first", file=sys.stderr)
        return 1
    paths = [f.name.removesuffix(".npz").replace("__", "/", 1) for f in files]
    images, worlds, thumbs = [], [], []
    for file in files:
        with np.load(file) as data:
            images.append(data["image"])
            worlds.append(data["world"])
            thumbs.append(data["thumbs"])
    names, y = np.unique([p.split("/")[0] for p in paths], return_inverse=True)
    groups = source_groups(np.stack(thumbs))
    sides = [make_windows(images, worlds, mirror) for mirror in (False, True)]

    everything = np.arange(len(y))
    outer = StratifiedGroupKFold(5, shuffle=True, random_state=args.seed)
    dev, test = next(outer.split(everything, y, groups))
    inner = StratifiedGroupKFold(5, shuffle=True, random_state=args.seed)
    folds = [(dev[a], dev[b]) for a, b in inner.split(dev, y[dev], groups[dev])]
    with MANIFEST.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(["path", "exercise", "source_group", "split", "cv_fold"])
        fold_of = {int(v): i for i, (_, held) in enumerate(folds) for v in held}
        for i, path in enumerate(paths):
            split = "dev" if i in fold_of else "test"
            writer.writerow([path, names[y[i]], groups[i], split, fold_of.get(i, "")])

    factories = model_factories(len(names), args.seed)
    cv: dict[str, dict[str, float]] = {}
    for name, factory in factories.items():
        held_out = np.zeros((len(y), len(names)))
        for train, held in folds:
            model = fit_model(name, factory(), sides, y, train)
            held_out[held] = predict_videos(name, model, sides[0], held, len(names))
        cv[name] = score(y[dev], held_out[dev])
        print(name, {k: round(v, 3) for k, v in cv[name].items()}, flush=True)

    best = max(cv, key=lambda name: cv[name]["macro_f1"])
    model = fit_model(best, factories[best](), sides, y, dev)
    probability = predict_videos(best, model, sides[0], test, len(names))
    predicted = np.where(probability.sum(axis=1) > 0, probability.argmax(axis=1), -1)
    labels = list(range(len(names)))
    report = {
        "selected": best,
        "seed": args.seed,
        "videos": {"dev": len(dev), "test": len(test)},
        "source_groups": {"all": int(groups.max()) + 1, "test": len(np.unique(groups[test]))},
        "windows": len(sides[0].video),
        "cv": cv,
        "test": score(y[test], probability),
        "test_ci95": bootstrap(y[test], probability, groups[test], args.seed),
        "test_per_class": classification_report(
            y[test], predicted, labels=labels, target_names=names, output_dict=True, zero_division=0
        ),
        "test_confusion": confusion_matrix(y[test], predicted, labels=[*labels, -1]).tolist(),
        "classes": names.tolist(),
        "test_predictions": [
            {
                "path": paths[i],
                "predicted": names[p] if p >= 0 else None,
                "confidence": round(float(row.max()), 3),
            }
            for i, p, row in zip(test, predicted, probability, strict=True)
        ],
        "versions": {p: version(p) for p in ("numpy", "scikit-learn", "torch", "mediapipe")}
        | {"python": platform.python_version()},
    }
    (BASE / "metrics.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    joblib.dump({"name": best, "model": model, "classes": names.tolist()}, BASE / "model.joblib")
    print("selected", best, report["test"], report["test_ci95"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
