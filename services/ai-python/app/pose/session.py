"""Vòng lặp dùng chung của các demo: đọc frame, nhận diện, hiển thị và ghi kết quả."""

import time
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from numpy.typing import NDArray

from app.pose.detector import PoseDetector
from app.pose.drawing import DrawOptions, render
from app.pose.metrics import FpsMeter, RunStats
from app.pose.serializer import RecordingWriter, save_frame
from app.pose.sources import FrameSource

WINDOW = "Pose Landmarker"
HELP = "Q quit | D debug | P points | B bones | L labels"


@dataclass(frozen=True)
class Outputs:
    display: bool = True
    video: Path | None = None
    recording: Path | None = None
    frames_dir: Path | None = None


class VideoWriter:
    """Mở file khi có frame đầu tiên; frame đổi kích thước (bật debug) được co về cỡ ban đầu."""

    def __init__(self, path: Path, fps: float) -> None:
        self._path = path
        self._fps = fps
        self._writer: cv2.VideoWriter | None = None
        self._size = (0, 0)

    def write(self, image: NDArray[np.uint8]) -> None:
        if self._writer is None:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._size = (image.shape[1], image.shape[0])
            self._writer = cv2.VideoWriter(
                str(self._path), cv2.VideoWriter.fourcc(*"mp4v"), self._fps, self._size
            )
            if not self._writer.isOpened():
                raise OSError(f"cannot write video: {self._path}")
        if (image.shape[1], image.shape[0]) != self._size:
            image = np.asarray(cv2.resize(image, self._size), dtype=np.uint8)
        self._writer.write(image)

    def close(self) -> None:
        if self._writer is not None:
            self._writer.release()


def handle_key(key: int, options: DrawOptions) -> bool:
    """Áp dụng phím bấm; trả về False khi người dùng muốn thoát."""
    match chr(key & 0xFF).lower() if key >= 0 else "":
        case "q":
            return False
        case "d":
            options.debug = not options.debug
        case "p":
            options.points = not options.points
        case "b":
            options.bones = not options.bones
        case "l":
            options.labels = {"none": "id", "id": "name", "name": "none"}[options.labels]  # type: ignore[assignment]
    return True


def _show(image: NDArray[np.uint8], options: DrawOptions) -> bool:
    cv2.imshow(WINDOW, image)
    keep_going = handle_key(cv2.waitKey(1), options)
    # Người dùng cũng có thể đóng cửa sổ bằng nút X.
    return keep_going and cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) >= 1


def run(
    source: FrameSource,
    detector: PoseDetector,
    options: DrawOptions,
    outputs: Outputs,
    max_frames: int | None = None,
) -> dict[str, float | int | None]:
    """Chạy tới hết nguồn, khi người dùng thoát hoặc đủ max_frames. Trả về số liệu tốc độ."""
    stats, meter = RunStats(), FpsMeter()
    with ExitStack() as cleanup:
        recording = video = None
        if outputs.recording:
            recording = cleanup.enter_context(
                RecordingWriter(
                    outputs.recording,
                    source=source.name,
                    model=detector.model_type,
                    source_fps=source.fps,
                )
            )
        if outputs.video:
            video = VideoWriter(outputs.video, source.fps or 30.0)
            cleanup.callback(video.close)
        if outputs.display:
            cleanup.callback(cv2.destroyAllWindows)

        started = time.perf_counter()
        for timestamp_ms, frame in source:
            rgb = np.asarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), dtype=np.uint8)
            result = detector.detect_video(rgb, timestamp_ms)
            stats.add(result)
            fps = meter.tick(time.perf_counter())
            if recording:
                recording.write(result)
            if outputs.frames_dir:
                save_frame(result, outputs.frames_dir, stats.frames - 1)
            if outputs.display or video:
                image = render(frame, result, options, fps if outputs.display else None)
                if video:
                    video.write(image)
                if outputs.display and not _show(image, options):
                    break
            if max_frames is not None and stats.frames >= max_frames:
                break
        return stats.summary(time.perf_counter() - started)
