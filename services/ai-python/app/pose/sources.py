"""Đọc frame từ file video hoặc webcam bằng OpenCV, giữ nguyên độ phân giải và mọi frame.

Khác app/pipeline/video.py: nơi đó lấy mẫu 15 FPS, giới hạn 60 giây cho video người dùng tải lên.
"""

import time
from collections.abc import Iterator
from pathlib import Path
from typing import Self

import cv2
import numpy as np
from numpy.typing import NDArray


class SourceError(Exception):
    """Không mở hoặc không đọc được nguồn hình."""


class FrameSource:
    """Lặp qua (timestamp_ms, ảnh BGR)."""

    def __init__(self, capture: cv2.VideoCapture, name: str, *, live: bool) -> None:
        self.name = name
        self.live = live
        self._capture = capture
        if not capture.isOpened():
            capture.release()
            raise SourceError(f"cannot open {name}")
        fps = capture.get(cv2.CAP_PROP_FPS)
        self.fps = float(fps) if 1 <= fps <= 240 else None

    @classmethod
    def from_video(cls, path: Path) -> Self:
        if not path.is_file():
            raise SourceError(f"video file not found: {path}")
        return cls(cv2.VideoCapture(str(path)), path.name, live=False)

    @classmethod
    def from_camera(cls, index: int, width: int, height: int) -> Self:
        capture = cv2.VideoCapture(index)
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        # Chỉ giữ frame mới nhất để hình không trễ dần khi suy luận chậm hơn camera.
        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cls(capture, f"camera {index}", live=True)

    def __iter__(self) -> Iterator[tuple[int, NDArray[np.uint8]]]:
        started = time.monotonic()
        count = 0
        while True:
            ok, image = self._capture.read()
            if not ok:
                break
            if self.live:
                timestamp_ms = round((time.monotonic() - started) * 1000)
            else:
                timestamp_ms = max(round(self._capture.get(cv2.CAP_PROP_POS_MSEC)), 0)
            yield timestamp_ms, np.asarray(image, dtype=np.uint8)
            count += 1
        if count == 0:
            raise SourceError(f"no frame could be read from {self.name}")
        if self.live:
            raise SourceError(f"{self.name} stopped sending frames")

    def close(self) -> None:
        self._capture.release()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
