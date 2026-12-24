"""Trích chuỗi khung xương từ mọi video của dataset Kaggle để huấn luyện nhận diện bài tập.

    python scripts/audit_kaggle_dataset.py            # chạy trước, tạo videos.csv
    python scripts/extract_pose_sequences.py --workers 5

Mỗi video cho một file .npz trong data/processed/exercise_classifier/sequences; file có sẵn
được giữ lại, nên bị ngắt thì chạy lại để làm tiếp.
"""

import argparse
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1]))

from app.pose import PoseDetector  # noqa: E402

DATA = Path(__file__).parents[1] / "data"
ROOT = DATA / "external" / "kaggle_workout"
OUT = DATA / "processed" / "exercise_classifier" / "sequences"
TARGET_FPS = 10.0
MAX_SECONDS = 30.0
MAX_SIDE = 640
THUMB = 32


def output_path(relative: str) -> Path:
    return OUT / (relative.replace("/", "__") + ".npz")


def extract(relative: str) -> str:
    """Ghi (x, y theo pixel, z, visibility) và tọa độ world; frame không thấy người là NaN."""
    target = output_path(relative)
    if target.exists():
        return "cached"
    cv2.setNumThreads(1)
    capture = cv2.VideoCapture(str(ROOT / "extracted" / relative))
    fps = capture.get(cv2.CAP_PROP_FPS) or 30.0
    image_rows, world_rows, times, thumbs = [], [], [], []
    index, next_time = 0, 0.0
    with PoseDetector("lite", "video") as detector:
        while capture.grab():
            time = index / fps
            index += 1
            if time > MAX_SECONDS:
                break
            if time + 1e-6 < next_time:
                continue
            next_time += 1 / TARGET_FPS
            ok, frame = capture.retrieve()
            if not ok:
                continue
            scale = MAX_SIDE / max(frame.shape[:2])
            if scale < 1:
                frame = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB).astype(np.uint8)
            result = detector.detect_video(rgb, round(time * 1000))
            image = np.full((33, 4), np.nan, np.float32)
            world = np.full((33, 3), np.nan, np.float32)
            if result.pose_detected:
                height, width = rgb.shape[:2]
                image[:] = [
                    (p.x * width, p.y * height, p.z * width, p.visibility) for p in result.landmarks
                ]
                world[:] = [(p.x, p.y, p.z) for p in result.world_landmarks]
            image_rows.append(image)
            world_rows.append(world)
            times.append(time)
            thumbs.append(cv2.resize(rgb, (THUMB, THUMB), interpolation=cv2.INTER_AREA))
    capture.release()
    if not times:
        return "no frames"
    keep = np.linspace(0, len(thumbs) - 1, 5).round().astype(int)
    partial = target.with_name("partial-" + target.name)
    np.savez_compressed(
        partial,
        image=np.stack(image_rows),
        world=np.stack(world_rows),
        time=np.array(times, np.float32),
        thumbs=np.stack([thumbs[i] for i in keep]),
    )
    partial.rename(target)
    return "ok"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=5)
    args = parser.parse_args()
    with (ROOT / "metadata" / "videos.csv").open(encoding="utf-8") as file:
        paths = [row["path"] for row in csv.DictReader(file)]
    OUT.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    with ProcessPoolExecutor(args.workers) as pool:
        for done, (path, status) in enumerate(
            zip(paths, pool.map(extract, paths), strict=True), start=1
        ):
            counts[status] = counts.get(status, 0) + 1
            if status == "no frames":
                print(f"no frames: {path}", file=sys.stderr)
            if done % 100 == 0:
                print(f"{done}/{len(paths)}", flush=True)
    print(counts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
