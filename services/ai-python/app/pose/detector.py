"""Lớp bọc duy nhất quanh MediaPipe Pose Landmarker (Tasks API).

    with PoseDetector(model_type="lite") as detector:
        result = detector.detect(rgb_image)

Chạy trên CPU. Một detector không dùng chung giữa nhiều luồng.
"""

import time
from pathlib import Path
from typing import Any, Literal, Self

import mediapipe as mp
import numpy as np
from numpy.typing import NDArray

from app.core.config import MODEL_SPECS, ModelType, model_path
from app.pose.schemas import PoseResult, landmarks_from_raw

RgbImage = NDArray[np.uint8]


class PoseModelError(Exception):
    """File model thiếu, hỏng hoặc MediaPipe không nạp được."""


def _checked_model(model_type: ModelType, path: Path | None) -> Path:
    file = path or model_path(model_type)
    hint = f"run: python scripts/download_pose_model.py {model_type}"
    if not file.is_file():
        raise PoseModelError(f"pose model not found: {file} ({hint})")
    # Đường dẫn tự chọn có thể là phiên bản khác nên chỉ loại file rỗng.
    size = file.stat().st_size
    if size == 0 or (path is None and size != MODEL_SPECS[model_type].size):
        raise PoseModelError(f"pose model has unexpected size {size}: {file} ({hint})")
    return file


class PoseDetector:
    """Nhận diện một người.

    running_mode="image": mỗi ảnh độc lập, dùng detect().
    running_mode="video": bám theo người giữa các frame, dùng detect_video() cho video và webcam.
    """

    def __init__(
        self,
        model_type: ModelType = "lite",
        running_mode: Literal["image", "video"] = "image",
        *,
        model_file: Path | None = None,
        min_detection_confidence: float = 0.5,
        min_presence_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        self.model_type = model_type
        self.running_mode = running_mode
        self._last_ms = -1
        self._landmarker: Any = None
        path = _checked_model(model_type, model_file)
        vision = mp.tasks.vision
        options = vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(path)),
            running_mode=vision.RunningMode[running_mode.upper()],
            num_poses=1,
            min_pose_detection_confidence=min_detection_confidence,
            min_pose_presence_confidence=min_presence_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        try:
            self._landmarker = vision.PoseLandmarker.create_from_options(options)
        except (OSError, RuntimeError, ValueError) as error:
            raise PoseModelError(f"cannot load pose model {path}: {error}") from error

    def detect(self, image: RgbImage) -> PoseResult:
        """Nhận diện trên một ảnh RGB uint8 [cao, rộng, 3]."""
        self._require("image")
        return self._run(image, None)

    def detect_video(self, image: RgbImage, timestamp_ms: int) -> PoseResult:
        """Nhận diện trên frame kế tiếp.

        MediaPipe đòi hỏi timestamp tăng nghiêm ngặt. Timestamp trùng hoặc lùi (gặp ở video lỗi)
        được đẩy lên 1 ms sau frame trước; giá trị đã dùng nằm trong kết quả.
        """
        self._require("video")
        self._last_ms = max(self._last_ms + 1, timestamp_ms)
        return self._run(image, self._last_ms)

    def _require(self, mode: str) -> None:
        if self._landmarker is None:
            raise RuntimeError("pose detector is closed")
        if self.running_mode != mode:
            raise RuntimeError(f"detector was created with running_mode={self.running_mode!r}")

    def _run(self, image: RgbImage, timestamp_ms: int | None) -> PoseResult:
        if image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] != 3 or image.size == 0:
            raise ValueError(
                "image must be a non-empty uint8 RGB array of shape [height, width, 3]"
            )
        started = time.perf_counter()
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(image, dtype=np.uint8)
        )
        if timestamp_ms is None:
            raw = self._landmarker.detect(mp_image)
        else:
            raw = self._landmarker.detect_for_video(mp_image, timestamp_ms)
        elapsed_ms = (time.perf_counter() - started) * 1000
        height, width = image.shape[:2]
        return PoseResult(
            timestamp_ms=timestamp_ms or 0,
            image_width=width,
            image_height=height,
            inference_ms=elapsed_ms,
            landmarks=landmarks_from_raw(raw.pose_landmarks[0]) if raw.pose_landmarks else (),
            world_landmarks=(
                landmarks_from_raw(raw.pose_world_landmarks[0]) if raw.pose_landmarks else ()
            ),
        )

    def close(self) -> None:
        """Giải phóng model; gọi nhiều lần không sao."""
        if self._landmarker is not None:
            self._landmarker.close()
            self._landmarker = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
