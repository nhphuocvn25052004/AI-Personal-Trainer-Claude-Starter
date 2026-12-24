"""Đọc video và lấy mẫu frame theo thời gian thật."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from numpy.typing import NDArray

SAMPLE_FPS = 15.0
MAX_DURATION_S = 60.0
MAX_SIDE_PX = 640
MAX_SOURCE_SIDE_PX = 4096


class VideoError(Exception):
    """Video không dùng được; `code` thuộc contract."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Frame:
    time_s: float
    rgb: NDArray[np.uint8]


def sample_frames(path: Path) -> Iterator[Frame]:
    """Trả về tối đa SAMPLE_FPS frame mỗi giây.

    Dùng timestamp của từng frame vì video từ trình duyệt thường khai báo FPS sai.
    """
    capture = cv2.VideoCapture(str(path))
    try:
        if not capture.isOpened():
            raise VideoError("invalid_video")
        next_time = 0.0
        count = 0
        while capture.grab():
            time_s = capture.get(cv2.CAP_PROP_POS_MSEC) / 1000
            if time_s > MAX_DURATION_S + 0.5:
                raise VideoError("video_too_long")
            if count and time_s < next_time:
                continue
            ok, image = capture.retrieve()
            if not ok or max(image.shape[:2]) > MAX_SOURCE_SIDE_PX:
                raise VideoError("invalid_video")
            scale = MAX_SIDE_PX / max(image.shape[:2])
            if scale < 1:
                image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            rgb = np.ascontiguousarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB), dtype=np.uint8)
            yield Frame(time_s, rgb)
            count += 1
            next_time = time_s + 1 / SAMPLE_FPS - 0.005
        if count == 0:
            raise VideoError("invalid_video")
    finally:
        capture.release()
