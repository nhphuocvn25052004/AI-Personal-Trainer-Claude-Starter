"""Vẽ skeleton bằng OpenCV. Ảnh vào và ra là BGR."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import cv2
import numpy as np
from numpy.typing import NDArray

from app.pose.landmarks import CONNECTIONS, LANDMARK_COUNT, BodyPart, body_part
from app.pose.schemas import DEFAULT_MIN_CONFIDENCE, Landmark, PoseResult

BgrImage = NDArray[np.uint8]
Color = tuple[int, int, int]

COLORS: dict[BodyPart, Color] = {
    "face": (200, 200, 200),
    "torso": (255, 255, 255),
    "left_arm": (0, 165, 255),  # cam
    "right_arm": (255, 200, 0),  # xanh lơ
    "left_leg": (80, 80, 255),  # đỏ
    "right_leg": (100, 220, 80),  # xanh lá
}
FONT = cv2.FONT_HERSHEY_SIMPLEX
PANEL_WIDTH = 470
ROW_HEIGHT = 17


@dataclass
class DrawOptions:
    points: bool = True
    bones: bool = True
    labels: Literal["none", "id", "name"] = "none"
    debug: bool = False
    min_confidence: float = DEFAULT_MIN_CONFIDENCE


def _pixels(landmarks: Sequence[Landmark], shape: tuple[int, ...]) -> list[tuple[int, int] | None]:
    height, width = shape[:2]
    # Điểm ngoài khung quá xa không vẽ được và làm OpenCV tràn số.
    return [
        (round(p.x * width), round(p.y * height))
        if p.x is not None and p.y is not None and abs(p.x) < 4 and abs(p.y) < 4
        else None
        for p in landmarks
    ]


def draw_pose(image: BgrImage, landmarks: Sequence[Landmark], options: DrawOptions) -> None:
    """Vẽ đè lên ảnh. Điểm kém tin cậy vẽ rỗng; xương nối tới điểm đó không được vẽ."""
    if not landmarks:
        return
    pixels = _pixels(landmarks, image.shape)
    scale = max(min(image.shape[:2]) / 480, 0.6)
    if options.bones:
        for part, pairs in CONNECTIONS.items():
            for a, b in pairs:
                start, end = pixels[a], pixels[b]
                reliable = landmarks[a].is_reliable(options.min_confidence) and landmarks[
                    b
                ].is_reliable(options.min_confidence)
                if start and end and reliable:
                    cv2.line(image, start, end, COLORS[part], round(2 * scale), cv2.LINE_AA)
    for landmark, center in zip(landmarks, pixels, strict=True):
        if center is None:
            continue
        color = COLORS[body_part(landmark.id)]
        if options.points:
            radius = round((2 if landmark.id <= 10 else 4) * scale)
            filled = landmark.is_reliable(options.min_confidence)
            cv2.circle(image, center, radius, color, cv2.FILLED if filled else 1, cv2.LINE_AA)
        if options.labels != "none":
            text = str(landmark.id) if options.labels == "id" else landmark.name
            _text(image, text, (center[0] + 6, center[1] - 4), 0.4 * scale, color)


def _text(image: BgrImage, text: str, origin: tuple[int, int], size: float, color: Color) -> None:
    cv2.putText(image, text, origin, FONT, size, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(image, text, origin, FONT, size, color, 1, cv2.LINE_AA)


def _debug_panel(result: PoseResult, height: int) -> BgrImage:
    panel = np.full((height, PANEL_WIDTH, 3), 30, dtype=np.uint8)

    def row(index: int, cells: Sequence[str], color: Color) -> None:
        for x, cell in zip((8, 34, 170, 236, 302, 368, 418), cells, strict=True):
            cv2.putText(
                panel, cell, (x, (index + 1) * ROW_HEIGHT), FONT, 0.4, color, 1, cv2.LINE_AA
            )

    row(0, ("id", "name", "x", "y", "z", "vis", "pres"), (255, 255, 255))
    for p in result.landmarks:
        coordinates = ("-" if v is None else f"{v:.3f}" for v in (p.x, p.y, p.z))
        row(
            p.id + 1,
            (str(p.id), p.name, *coordinates, f"{p.visibility:.2f}", f"{p.presence:.2f}"),
            COLORS[body_part(p.id)],
        )
    return panel


def render(
    frame: BgrImage, result: PoseResult, options: DrawOptions, display_fps: float | None = None
) -> BgrImage:
    """Trả về ảnh mới gồm skeleton, dòng trạng thái và bảng tọa độ khi bật debug."""
    image = frame.copy()
    draw_pose(image, result.landmarks, options)
    if result.pose_detected:
        confidence = sum(p.confidence for p in result.landmarks) / result.landmark_count
        status, color = f"Pose: detected ({confidence:.2f})", (100, 220, 80)
    else:
        status, color = "Pose: not detected", (80, 80, 255)
    _text(image, status, (10, 24), 0.6, color)
    speed = f"Inference: {result.inference_ms:.1f} ms"
    if display_fps is not None:
        speed = f"Display FPS: {display_fps:.1f} | {speed}"
    _text(image, speed, (10, 48), 0.5, (255, 255, 255))
    if not options.debug:
        return image
    height = max(image.shape[0], (LANDMARK_COUNT + 2) * ROW_HEIGHT)
    canvas = np.zeros((height, image.shape[1] + PANEL_WIDTH, 3), dtype=np.uint8)
    canvas[: image.shape[0], : image.shape[1]] = image
    canvas[:, image.shape[1] :] = _debug_panel(result, height)
    return canvas
