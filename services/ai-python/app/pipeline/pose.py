"""Chuyển kết quả PoseDetector của cả video thành mảng cho phần phân tích động tác."""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from app.pipeline.video import Frame
from app.pose.detector import PoseDetector
from app.pose.landmarks import LANDMARK_COUNT

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class PoseSequence:
    """points có dạng [frame, landmark, (x, y)], cùng đơn vị chiều cao ảnh trên cả hai trục.

    Trục y hướng xuống. Frame không thấy người có points là NaN và visibility bằng 0.
    """

    times: FloatArray
    points: FloatArray
    visibility: FloatArray


def estimate(frames: Iterable[Frame], model_file: Path) -> PoseSequence:
    times: list[float] = []
    points: list[FloatArray] = []
    visibility: list[FloatArray] = []
    with PoseDetector(running_mode="video", model_file=model_file) as detector:
        for frame in frames:
            result = detector.detect_video(frame.rgb, round(frame.time_s * 1000))
            times.append(result.timestamp_ms / 1000)
            if not result.pose_detected:
                points.append(np.full((LANDMARK_COUNT, 2), np.nan))
                visibility.append(np.zeros(LANDMARK_COUNT))
                continue
            # Nhân x với tỉ lệ khung hình, nếu không góc khớp sẽ méo khi video không vuông.
            aspect = result.image_width / result.image_height
            xy = np.array([(p.x, p.y) for p in result.landmarks], dtype=np.float64)
            points.append(xy * (aspect, 1.0))
            visibility.append(np.array([p.visibility for p in result.landmarks]))
    return PoseSequence(np.array(times), np.array(points), np.array(visibility))
