"""Ước lượng tư thế bằng MediaPipe Pose Landmarker."""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import mediapipe as mp
import numpy as np
from numpy.typing import NDArray

from app.pipeline.video import Frame

LANDMARK_COUNT = 33
FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class PoseSequence:
    """points có dạng [frame, landmark, (x, y)], cùng đơn vị chiều cao ảnh trên cả hai trục.

    Trục y hướng xuống. Frame không thấy người có points là NaN và visibility bằng 0.
    """

    times: FloatArray
    points: FloatArray
    visibility: FloatArray


def estimate(frames: Iterable[Frame], model_path: Path) -> PoseSequence:
    vision = mp.tasks.vision
    options = vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
    )
    times: list[float] = []
    points: list[FloatArray] = []
    visibility: list[FloatArray] = []
    last_ms = -1
    with vision.PoseLandmarker.create_from_options(options) as landmarker:
        for frame in frames:
            last_ms = max(last_ms + 1, round(frame.time_s * 1000))
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame.rgb)
            poses = landmarker.detect_for_video(image, last_ms).pose_landmarks
            times.append(last_ms / 1000)
            if not poses:
                points.append(np.full((LANDMARK_COUNT, 2), np.nan))
                visibility.append(np.zeros(LANDMARK_COUNT))
                continue
            # Nhân x với tỉ lệ khung hình, nếu không góc khớp sẽ méo khi video không vuông.
            aspect = frame.rgb.shape[1] / frame.rgb.shape[0]
            points.append(np.array([(p.x * aspect, p.y) for p in poses[0]]))
            visibility.append(np.array([p.visibility for p in poses[0]]))
    return PoseSequence(np.array(times), np.array(points), np.array(visibility))
