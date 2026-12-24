"""Ghi và đọc landmark dạng JSON. JSON không bao giờ chứa NaN hay Infinity."""

import json
from pathlib import Path
from typing import Any, Self

from app.pose.schemas import PoseRecording, PoseResult

DECIMALS = 6


def _rounded(value: Any) -> Any:
    if isinstance(value, float):
        return round(value, DECIMALS)
    if isinstance(value, dict):
        return {key: _rounded(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_rounded(item) for item in value]
    return value


def to_json(result: PoseResult) -> str:
    # allow_nan=False: thà báo lỗi còn hơn ghi ra file không phải JSON hợp lệ.
    return json.dumps(_rounded(result.model_dump(mode="json")), allow_nan=False)


def save_frame(result: PoseResult, directory: Path, index: int) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"frame_{index:06d}.json"
    path.write_text(to_json(result) + "\n", encoding="utf-8")
    return path


def load_recording(path: Path) -> PoseRecording:
    return PoseRecording.model_validate_json(path.read_bytes())


class RecordingWriter:
    """Ghi PoseRecording từng frame một, nên không giữ cả video trong bộ nhớ.

    File vẫn là JSON hoàn chỉnh khi vòng lặp dừng giữa chừng vì lỗi hoặc người dùng thoát.
    """

    def __init__(self, path: Path, *, source: str, model: str, source_fps: float | None) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        header = {"schema_version": 1, "source": source, "model": model, "source_fps": source_fps}
        text = json.dumps(header, ensure_ascii=False, allow_nan=False)
        self._file = path.open("w", encoding="utf-8")
        self._file.write(text[:-1] + ', "frames": [')
        self._separator = "\n"

    def write(self, result: PoseResult) -> None:
        self._file.write(self._separator + to_json(result))
        self._separator = ",\n"

    def close(self) -> None:
        if not self._file.closed:
            self._file.write("\n]}\n")
            self._file.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
