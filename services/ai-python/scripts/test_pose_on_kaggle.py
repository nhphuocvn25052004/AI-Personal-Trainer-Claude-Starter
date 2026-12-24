"""Chạy Pose Landmarker lite, full, heavy trên video mẫu của dataset và so sánh.

    python scripts/audit_kaggle_dataset.py          # chạy trước, tạo dataset_audit.json
    python scripts/test_pose_on_kaggle.py --per-exercise 8

Mọi video dùng cùng cấu hình và xử lý lần lượt, để số liệu tốc độ so sánh được với nhau.
Không có ground truth: tỉ lệ nhận diện KHÔNG phải độ chính xác của khớp.
"""

import argparse
import csv
import json
import os
import platform
import sys
import time
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Self

import cv2
import mediapipe as mp
import numpy as np

SERVICE_ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(SERVICE_ROOT))

from app.core.config import MODEL_SPECS, MODEL_TYPES, ModelType  # noqa: E402
from app.pose.detector import PoseDetector, PoseModelError  # noqa: E402
from app.pose.drawing import DrawOptions, render  # noqa: E402
from app.pose.landmarks import LANDMARK_COUNT  # noqa: E402
from app.pose.metrics import RunStats  # noqa: E402
from app.pose.schemas import DEFAULT_MIN_CONFIDENCE, PoseResult  # noqa: E402
from app.pose.serializer import DECIMALS, RecordingWriter, load_recording  # noqa: E402
from app.pose.session import VideoWriter  # noqa: E402
from app.pose.sources import FrameSource, SourceError  # noqa: E402

DATASET_ROOT = SERVICE_ROOT / "data" / "external" / "kaggle_workout" / "extracted"
OUTPUT = SERVICE_ROOT / "data" / "processed" / "pose_landmarks"
PRIORITY_EXERCISES = ("squat", "push-up", "barbell biceps curl")
CONFIG = {
    "running_mode": "video",
    "num_poses": 1,
    "min_detection_confidence": 0.5,
    "min_presence_confidence": 0.5,
    "min_tracking_confidence": 0.5,
    "delegate": "CPU",
    "reliable_landmark_threshold": DEFAULT_MIN_CONFIDENCE,
}
MAX_ANNOTATED_SIDE_PX = 960


@dataclass
class RunResult:
    video: str
    exercise: str
    model: str
    sample: str = "main"  # main: lấy đều; extra: ca khó chọn tay
    status: str = "ok"
    error: str = ""
    frames: int = 0
    detected_frames: int = 0
    missed_frames: int = 0
    detection_rate: float | None = None
    valid_landmark_rate: float | None = None
    inference_ms_mean: float | None = None
    inference_ms_p95: float | None = None
    inference_fps: float | None = None
    processing_s: float | None = None  # giải mã + nhận diện, không gồm vẽ và ghi file
    processing_fps: float | None = None


class LandmarkCsv:
    """Mỗi dòng là một landmark của một frame; frame không có người thì không có dòng nào."""

    HEADER = "frame,timestamp_ms,landmark_id,name,x,y,z,visibility,presence,world_x,world_y,world_z"

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._file = path.open("w", newline="", encoding="utf-8")
        self._writer = csv.writer(self._file)
        self._writer.writerow(self.HEADER.split(","))

    def write(self, index: int, result: PoseResult) -> None:
        def number(value: float | None) -> float | str:
            return "" if value is None else round(value, DECIMALS)

        for p, w in zip(result.landmarks, result.world_landmarks, strict=True):
            values = (p.x, p.y, p.z, p.visibility, p.presence, w.x, w.y, w.z)
            self._writer.writerow(
                (index, result.timestamp_ms, p.id, p.name, *(number(v) for v in values))
            )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self._file.close()


def select_videos(
    videos: Sequence[dict[str, Any]], exercises: Iterable[str], per_exercise: int
) -> list[dict[str, Any]]:
    """Lấy đều theo thứ tự tên trong mỗi nhóm, bỏ file hỏng và file trùng nội dung.

    Không lọc theo kết quả nhận diện, để không vô tình chỉ giữ video dễ.
    """
    chosen: list[dict[str, Any]] = []
    for exercise in exercises:
        seen: set[str] = set()
        group = []
        for video in videos:
            if video["exercise"] != exercise or video["status"] == "unreadable":
                continue
            if video["sha256"] not in seen:
                seen.add(video["sha256"])
                group.append(video)
        count = min(per_exercise, len(group))
        chosen += [group[round((i + 0.5) * len(group) / count - 0.5)] for i in range(count)]
    return chosen


def output_paths(output: Path, video: str, model: str) -> tuple[Path, Path, Path]:
    relative = Path(video)
    # Giữ phần mở rộng gốc trong tên để hai file cùng tên khác định dạng không ghi đè nhau.
    name = f"{relative.stem}_{relative.suffix.lstrip('.').lower()}.{model}"
    return (
        output / "json" / relative.parent / f"{name}.json",
        output / "csv" / relative.parent / f"{name}.csv",
        output / "annotated_videos" / relative.parent / f"{name}.mp4",
    )


def _shrink(image: np.ndarray[Any, np.dtype[np.uint8]]) -> np.ndarray[Any, np.dtype[np.uint8]]:
    scale = MAX_ANNOTATED_SIDE_PX / max(image.shape[:2])
    if scale >= 1:
        return image
    # Bộ nén video cần kích thước chẵn.
    size = tuple(round(side * scale / 2) * 2 for side in (image.shape[1], image.shape[0]))
    return np.asarray(cv2.resize(image, size, interpolation=cv2.INTER_AREA), dtype=np.uint8)


def process(root: Path, video: dict[str, Any], model: ModelType, output: Path) -> RunResult:
    run = RunResult(video["path"], video["exercise"], model)
    json_path, csv_path, video_path = output_paths(output, video["path"], model)
    stats, reliable, busy_s = RunStats(), 0, 0.0
    try:
        with (
            FrameSource.from_video(root / video["path"]) as source,
            PoseDetector(model, "video") as detector,
            RecordingWriter(
                json_path, source=video["path"], model=model, source_fps=source.fps
            ) as recording,
            LandmarkCsv(csv_path) as table,
        ):
            video_path.parent.mkdir(parents=True, exist_ok=True)
            annotated = VideoWriter(video_path, source.fps or 30.0)
            try:
                mark = time.perf_counter()
                for timestamp_ms, frame in source:
                    rgb = np.asarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), dtype=np.uint8)
                    result = detector.detect_video(rgb, timestamp_ms)
                    busy_s += time.perf_counter() - mark
                    stats.add(result)
                    reliable += sum(p.is_reliable() for p in result.landmarks)
                    recording.write(result)
                    table.write(stats.frames - 1, result)
                    annotated.write(render(_shrink(frame), result, DrawOptions()))
                    mark = time.perf_counter()
            finally:
                annotated.close()
    except (PoseModelError, SourceError, OSError, RuntimeError, ValueError, cv2.error) as error:
        run.status, run.error = "failed", f"{type(error).__name__}: {error}"
    summary = stats.summary(busy_s)
    run.frames, run.detected_frames = stats.frames, stats.detected
    run.missed_frames = stats.frames - stats.detected
    if stats.frames:
        run.detection_rate = round(stats.detected / stats.frames, 4)
        run.processing_s = round(busy_s, 2)
        run.processing_fps = summary["end_to_end_fps"]
        run.inference_ms_mean = summary["inference_ms_mean"]
        run.inference_ms_p95 = summary["inference_ms_p95"]
        run.inference_fps = summary["inference_fps"]
    if stats.detected:
        run.valid_landmark_rate = round(reliable / (stats.detected * LANDMARK_COUNT), 4)
    return run


def model_gap(first: Path, second: Path) -> float | None:
    """Khoảng cách trung vị giữa cùng một khớp ở hai model, theo phần trăm chiều dài thân.

    Chỉ tính điểm cả hai model đều tin cậy. Đây là mức khác nhau, không phải sai số.
    """
    gaps: list[float] = []
    for a, b in zip(load_recording(first).frames, load_recording(second).frames, strict=False):
        if not (a.pose_detected and b.pose_detected):
            continue
        size = np.array([a.image_width, a.image_height], dtype=np.float64)
        pa, pb = (
            np.array([(p.x, p.y) for p in r.landmarks], dtype=np.float64) * size for r in (a, b)
        )
        torso = float(np.linalg.norm(pb[[11, 12]].mean(axis=0) - pb[[23, 24]].mean(axis=0)))
        if not torso > 0:
            continue
        both = [
            p.is_reliable() and q.is_reliable()
            for p, q in zip(a.landmarks, b.landmarks, strict=True)
        ]
        gaps += (np.linalg.norm(pa - pb, axis=1)[both] / torso * 100).tolist()
    return round(float(np.median(gaps)), 2) if gaps else None


def compare(results: Sequence[RunResult]) -> list[dict[str, Any]]:
    """Gộp theo model; trung bình có trọng số theo số frame.

    ALL và từng bài tập chỉ gồm mẫu chính. Ca khó chọn tay nằm riêng ở EXTRA để không làm lệch.
    """
    # Chỉ gộp video mà mọi model đều chạy được, nếu không các model được so trên dữ liệu khác nhau.
    failed = {r.video for r in results if r.status != "ok"}
    usable = [r for r in results if r.video not in failed]
    rows = []
    main_runs = [r for r in usable if r.sample == "main"]
    groups = {"ALL": main_runs}
    for exercise in dict.fromkeys(r.exercise for r in main_runs):
        groups[exercise] = [r for r in main_runs if r.exercise == exercise]
    groups["EXTRA"] = [r for r in usable if r.sample == "extra"]
    for exercise, runs in groups.items():
        for model in dict.fromkeys(r.model for r in runs):
            group = [r for r in runs if r.model == model]
            frames = sum(r.frames for r in group)
            detected = sum(r.detected_frames for r in group)
            inference_s = sum((r.inference_ms_mean or 0) * r.frames for r in group) / 1000
            busy_s = sum(r.processing_s or 0 for r in group)
            valid = sum((r.valid_landmark_rate or 0) * r.detected_frames for r in group)
            rows.append(
                {
                    "exercise": exercise,
                    "model": model,
                    "videos": len(group),
                    "frames": frames,
                    "detected_frames": detected,
                    "missed_frames": frames - detected,
                    "detection_rate": round(detected / frames, 4) if frames else None,
                    "valid_landmark_rate": round(valid / detected, 4) if detected else None,
                    "inference_ms_mean": round(inference_s * 1000 / frames, 2) if frames else None,
                    "inference_fps": round(frames / inference_s, 1) if inference_s else None,
                    "processing_fps": round(frames / busy_s, 1) if busy_s else None,
                    "processing_s": round(busy_s, 1),
                }
            )
    return rows


def _write_csv(path: Path, rows: Sequence[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _table(rows: Sequence[dict[str, Any]], columns: Sequence[str]) -> str:
    lines = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    lines += [
        "| " + " | ".join("" if r[c] is None else str(r[c]) for c in columns) + " |" for r in rows
    ]
    return "\n".join(lines)


def write_summary(
    path: Path,
    results: Sequence[RunResult],
    comparison: Sequence[dict[str, Any]],
    gaps: dict[str, float | None],
    environment: dict[str, Any],
) -> None:
    failures = [r for r in results if r.status != "ok"]
    lowest = sorted(
        (r for r in results if r.detection_rate is not None), key=lambda r: r.detection_rate or 0
    )[:12]
    columns = [c for c in comparison[0] if c != "processing_s"] if comparison else []
    parts = [
        "# Kiểm thử Pose Landmarker trên dataset Kaggle",
        "File này do `scripts/test_pose_on_kaggle.py` sinh ra và bị ghi đè khi chạy lại.",
        "Tỉ lệ nhận diện là phần frame MediaPipe báo có người, **không phải độ chính xác của "
        "khớp**: dataset không có ground truth.",
        "## Cấu hình",
        "```json\n" + json.dumps(environment, ensure_ascii=False, indent=1) + "\n```",
        "## So sánh model",
        _table(comparison, columns) if comparison else "Không có video nào mọi model đều chạy.",
        "`ALL` và từng bài tập là mẫu lấy đều theo tên file; `EXTRA` là ca khó chọn tay. "
        "`valid_landmark_rate`: phần landmark có min(visibility, presence) ≥ 0,5 trong các frame "
        "có người. `processing_fps`: gồm giải mã và nhận diện, không gồm vẽ và ghi file.",
        "Khác biệt vị trí trung vị so với heavy, theo % chiều dài thân (không phải sai số): "
        + ", ".join(f"{model} {gap}" for model, gap in gaps.items()),
        "## Tỉ lệ nhận diện thấp nhất",
        _table(
            [asdict(r) for r in lowest],
            ("video", "model", "frames", "detection_rate", "valid_landmark_rate"),
        ),
        "## Xử lý thất bại",
        _table([asdict(r) for r in failures], ("video", "model", "frames", "error"))
        if failures
        else "Không có.",
    ]
    path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Kiểm thử Pose Landmarker trên dataset Kaggle")
    parser.add_argument("--root", type=Path, default=DATASET_ROOT)
    parser.add_argument("--audit", type=Path, default=OUTPUT / "reports" / "dataset_audit.json")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--exercises", nargs="+", default=PRIORITY_EXERCISES)
    parser.add_argument("--per-exercise", type=int, default=8)
    parser.add_argument("--extra", nargs="*", default=[], help="video thêm, theo đường dẫn audit")
    parser.add_argument("--models", nargs="+", choices=MODEL_TYPES, default=MODEL_TYPES)
    args = parser.parse_args()
    if not args.audit.is_file():
        print(f"error: {args.audit} not found, run audit_kaggle_dataset.py", file=sys.stderr)
        return 1
    audit = json.loads(args.audit.read_text(encoding="utf-8"))["videos"]
    by_path = {v["path"]: v for v in audit}
    missing = [f"video {p!r}" for p in args.extra if p not in by_path]
    names = {v["exercise"] for v in audit}
    missing += [f"exercise {e!r}" for e in args.exercises if e not in names]
    if missing or args.per_exercise < 1:
        print(f"error: not in dataset: {', '.join(missing) or 'per-exercise < 1'}", file=sys.stderr)
        return 1
    chosen = select_videos(audit, args.exercises, args.per_exercise)
    taken = {v["path"] for v in chosen}
    chosen += [by_path[p] for p in dict.fromkeys(args.extra) if p not in taken]

    results = []
    for number, video in enumerate(chosen, 1):
        for model in args.models:
            run = process(args.root, video, model, args.output)
            run.sample = "main" if video["path"] in taken else "extra"
            results.append(run)
            print(
                f"[{number}/{len(chosen)}] {run.video} {model}: {run.status} "
                f"rate={run.detection_rate} fps={run.inference_fps} {run.error}",
                flush=True,
            )

    reports = args.output / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    _write_csv(reports / "pose_test_results.csv", [asdict(r) for r in results])
    comparison = compare(results)
    if comparison:
        _write_csv(reports / "model_comparison.csv", comparison)
    ok = {(r.video, r.model) for r in results if r.status == "ok"}
    gaps: dict[str, float | None] = {}
    for model in args.models:
        pairs = [
            model_gap(
                output_paths(args.output, v["path"], model)[0],
                output_paths(args.output, v["path"], "heavy")[0],
            )
            for v in chosen
            if v["path"] in taken
            and model != "heavy"
            and (v["path"], model) in ok
            and (v["path"], "heavy") in ok
        ]
        values = [gap for gap in pairs if gap is not None]
        if values:
            gaps[model] = round(float(np.median(values)), 2)
    environment = {
        **CONFIG,
        "mediapipe": mp.__version__,
        "opencv": cv2.__version__,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "model_sha256": {m: MODEL_SPECS[m].sha256 for m in args.models},
        "videos": [v["path"] for v in chosen],
    }
    write_summary(reports / "summary.md", results, comparison, gaps, environment)
    print(json.dumps([r for r in comparison if r["exercise"] == "ALL"], ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
