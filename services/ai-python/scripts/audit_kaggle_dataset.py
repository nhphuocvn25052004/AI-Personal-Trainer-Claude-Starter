"""Kiểm tra mọi video trong một thư mục dataset và ghi metadata.

    python scripts/audit_kaggle_dataset.py

Nhãn bài tập là tên thư mục chứa video. "Thấy người" do chính MediaPipe lite ước lượng trên vài
frame, nên chỉ dùng để lọc sơ bộ, không phải nhãn đúng.
"""

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import cv2
import numpy as np

SERVICE_ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(SERVICE_ROOT))

from app.pose.detector import PoseDetector  # noqa: E402

DATASET = SERVICE_ROOT / "data" / "external" / "kaggle_workout"
REPORTS = SERVICE_ROOT / "data" / "processed" / "pose_landmarks" / "reports"
VIDEO_SUFFIXES = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}
SAMPLED_FRAMES = 8
MAX_SIDE_PX = 640


@dataclass
class VideoInfo:
    path: str
    exercise: str
    container: str
    size_bytes: int
    sha256: str
    status: str = "ok"  # ok | truncated | unreadable
    codec: str = ""
    width: int = 0
    height: int = 0
    fps: float = 0.0
    declared_frames: int = 0
    decoded_frames: int = 0
    duration_s: float = 0.0
    brightness: float = 0.0  # trung bình độ sáng 0-255 của các frame lấy mẫu
    sampled_frames: int = 0
    person_frames: int = 0
    reliable_landmark_ratio: float = 0.0
    person: str = "unknown"  # clear | partial | none | unknown


def person_level(person_frames: int, sampled: int, reliable_ratio: float) -> str:
    if sampled == 0:
        return "unknown"
    if person_frames == 0:
        return "none"
    return "clear" if person_frames / sampled >= 0.75 and reliable_ratio >= 0.6 else "partial"


def inspect(path: Path, root: Path, detector: PoseDetector) -> VideoInfo:
    with path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    relative = path.relative_to(root)
    info = VideoInfo(
        path=relative.as_posix(),
        exercise=relative.parent.as_posix(),
        container=path.suffix.lower().lstrip("."),
        size_bytes=path.stat().st_size,
        sha256=digest,
    )
    capture = cv2.VideoCapture(str(path))
    try:
        info.fps = round(capture.get(cv2.CAP_PROP_FPS), 3)
        info.declared_frames = max(int(capture.get(cv2.CAP_PROP_FRAME_COUNT)), 0)
        fourcc = int(capture.get(cv2.CAP_PROP_FOURCC)) & 0xFFFFFFFF
        info.codec = fourcc.to_bytes(4, "little").decode("ascii", "replace").strip("\0")
        total = max(info.declared_frames, 1)
        wanted = {round((i + 0.5) * total / SAMPLED_FRAMES) for i in range(SAMPLED_FRAMES)}
        brightness: list[float] = []
        reliable: list[float] = []
        last_ms = 0.0
        # Giải mã hết file: số frame khai báo trong header không cho biết video có bị cắt cụt.
        while capture.grab():
            index = info.decoded_frames
            info.decoded_frames += 1
            last_ms = max(last_ms, capture.get(cv2.CAP_PROP_POS_MSEC))
            if index not in wanted:
                continue
            ok, image = capture.retrieve()
            if not ok:
                continue
            info.height, info.width = image.shape[:2]
            scale = min(MAX_SIDE_PX / max(image.shape[:2]), 1.0)
            small = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            brightness.append(float(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).mean()))
            rgb = np.asarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB), dtype=np.uint8)
            result = detector.detect(rgb)
            if result.pose_detected:
                points = result.landmarks
                reliable.append(sum(p.is_reliable() for p in points) / len(points))
    finally:
        capture.release()

    if info.decoded_frames == 0 or not brightness:
        info.status = "unreadable"
        return info
    # Header thường lệch vài frame so với thực tế; chỉ coi là cắt cụt khi thiếu nhiều.
    if info.decoded_frames < 0.9 * info.declared_frames:
        info.status = "truncated"
    info.duration_s = round(last_ms / 1000 + (1 / info.fps if info.fps > 0 else 0), 2)
    info.brightness = round(float(np.mean(brightness)), 1)
    info.sampled_frames = len(brightness)
    info.person_frames = len(reliable)
    info.reliable_landmark_ratio = round(float(np.mean(reliable)), 3) if reliable else 0.0
    info.person = person_level(
        info.person_frames, info.sampled_frames, info.reliable_landmark_ratio
    )
    return info


_detector: PoseDetector | None = None


def _inspect_in_worker(path: Path, root: Path) -> VideoInfo:
    global _detector
    if _detector is None:
        cv2.setNumThreads(1)
        _detector = PoseDetector("lite")
    return inspect(path, root, _detector)


def find_videos(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if p.suffix.lower() in VIDEO_SUFFIXES and p.is_file())


def summarize(videos: list[VideoInfo]) -> dict[str, object]:
    by_exercise: dict[str, list[VideoInfo]] = defaultdict(list)
    by_hash: dict[str, list[str]] = defaultdict(list)
    for video in videos:
        by_exercise[video.exercise].append(video)
        by_hash[video.sha256].append(video.path)
    return {
        "videos": len(videos),
        "status": dict(Counter(v.status for v in videos)),
        "containers": dict(Counter(v.container for v in videos)),
        "codecs": dict(Counter(v.codec for v in videos)),
        "person": dict(Counter(v.person for v in videos)),
        "total_duration_s": round(sum(v.duration_s for v in videos), 1),
        "duplicate_groups": [paths for paths in by_hash.values() if len(paths) > 1],
        "exercises": {
            name: {
                "videos": len(group),
                "duration_s": round(sum(v.duration_s for v in group), 1),
                "person_clear": sum(v.person == "clear" for v in group),
            }
            for name, group in sorted(by_exercise.items())
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Kiểm tra video trong dataset")
    parser.add_argument("--root", type=Path, default=DATASET / "extracted")
    parser.add_argument("--metadata-dir", type=Path, default=DATASET / "metadata")
    parser.add_argument("--reports-dir", type=Path, default=REPORTS)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    paths = find_videos(args.root)
    if not paths:
        print(f"error: no video found in {args.root}", file=sys.stderr)
        return 1
    with ProcessPoolExecutor(args.workers) as pool:
        videos = list(pool.map(_inspect_in_worker, paths, [args.root] * len(paths)))

    args.metadata_dir.mkdir(parents=True, exist_ok=True)
    args.reports_dir.mkdir(parents=True, exist_ok=True)
    with (args.metadata_dir / "videos.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, [f.name for f in fields(VideoInfo)])
        writer.writeheader()
        writer.writerows(asdict(v) for v in videos)
    summary = summarize(videos)
    report = {"summary": summary, "videos": [asdict(v) for v in videos]}
    text = json.dumps(report, ensure_ascii=False, indent=1, allow_nan=False)
    (args.reports_dir / "dataset_audit.json").write_text(text + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
