"""Đo tốc độ. Suy luận và toàn vòng lặp được đo riêng vì chúng trả lời hai câu hỏi khác nhau."""

from collections import deque
from dataclasses import dataclass, field

import numpy as np

from app.pose.schemas import PoseResult


class FpsMeter:
    """FPS của vòng lặp trong khoảng frame gần nhất, gồm cả đọc camera và vẽ."""

    def __init__(self, window: int = 30) -> None:
        self._times: deque[float] = deque(maxlen=window)

    def tick(self, now_s: float) -> float:
        self._times.append(now_s)
        elapsed = self._times[-1] - self._times[0]
        return (len(self._times) - 1) / elapsed if elapsed > 0 else 0.0


@dataclass
class RunStats:
    """Tổng kết một lần chạy. Bỏ thời gian suy luận của frame đầu vì gồm cả khởi động."""

    frames: int = 0
    detected: int = 0
    inference_ms: list[float] = field(default_factory=list)

    def add(self, result: PoseResult) -> None:
        self.frames += 1
        self.detected += result.pose_detected
        if self.frames > 1:
            self.inference_ms.append(result.inference_ms)

    def summary(self, wall_s: float) -> dict[str, float | int | None]:
        times = np.array(self.inference_ms)
        mean = float(times.mean()) if times.size else None
        return {
            "frames": self.frames,
            "detected_frames": self.detected,
            "missed_ratio": round(1 - self.detected / self.frames, 4) if self.frames else None,
            "inference_ms_mean": round(mean, 2) if mean else None,
            "inference_ms_p95": round(float(np.percentile(times, 95)), 2) if times.size else None,
            "inference_fps": round(1000 / mean, 1) if mean else None,
            "end_to_end_fps": round(self.frames / wall_s, 1) if wall_s > 0 else None,
        }
