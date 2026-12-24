"""Video điện thoại: ảnh lưu nằm ngang, góc xoay nằm trong metadata của MP4."""

import struct
from pathlib import Path

import cv2
import numpy as np

from app.pipeline.video import sample_frames


def matrix(*values: float) -> bytes:
    a, b, c, d, tx, ty = (int(v * 65536) for v in values)
    return struct.pack(">9i", a, b, 0, c, d, 0, tx, ty, 1 << 30)


def test_rotation_metadata_is_applied(tmp_path: Path) -> None:
    path = tmp_path / "phone.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter.fourcc(*"mp4v"), 15, (64, 48))
    image = np.zeros((48, 64, 3), dtype=np.uint8)
    image[:, :32] = 255  # nửa trái sáng; xoay 90° theo chiều kim đồng hồ thành nửa trên
    for _ in range(5):
        writer.write(image)
    writer.release()

    data = path.read_bytes()
    identity = matrix(1, 0, 0, 1, 0, 0)
    track = data.index(identity, data.index(b"tkhd"))
    rotated = matrix(0, 1, -1, 0, 48, 0)
    path.write_bytes(data[:track] + rotated + data[track + len(identity) :])

    frame = next(sample_frames(path)).rgb
    assert frame.shape == (64, 48, 3)
    assert frame[:28].mean() > 200
    assert frame[36:].mean() < 50
