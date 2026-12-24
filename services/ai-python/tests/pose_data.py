"""Landmark tổng hợp cho test, không cần MediaPipe hay model."""

from types import SimpleNamespace
from typing import Any

from app.pose.landmarks import LANDMARK_COUNT
from app.pose.schemas import PoseResult, landmarks_from_raw


def raw(**changes: Any) -> Any:
    return SimpleNamespace(
        **{"x": 0.5, "y": 0.5, "z": 0.0, "visibility": 0.9, "presence": 0.8, **changes}
    )


def pose_result(*points: Any, detected: bool = True, timestamp_ms: int = 0) -> PoseResult:
    """points thay các landmark đầu tiên; phần còn lại là giá trị mặc định."""
    landmarks = landmarks_from_raw([*points, *[raw()] * (LANDMARK_COUNT - len(points))])
    return PoseResult(
        timestamp_ms=timestamp_ms,
        image_width=64,
        image_height=48,
        inference_ms=5,
        landmarks=landmarks if detected else (),
        world_landmarks=landmarks if detected else (),
    )
