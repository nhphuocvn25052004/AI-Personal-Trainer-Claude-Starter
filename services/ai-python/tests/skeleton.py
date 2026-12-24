"""Khung xương 2D giả lập nhìn từ bên hông, để kiểm tra logic với đáp án biết trước."""

import numpy as np

from app.pipeline.pose import PoseSequence
from app.pose.landmarks import LANDMARK_COUNT

FPS = 15


def squat_angles(reps: int, bottom: float = 80, top: float = 175, rep_s: float = 3) -> np.ndarray:
    """Góc gối theo thời gian: đứng 1 giây, rồi mỗi rep là một chu kỳ cosin và 0,5 giây nghỉ."""
    t = np.linspace(0, 1, round(rep_s * FPS))
    rep = top - (top - bottom) * (1 - np.cos(2 * np.pi * t)) / 2
    rest = np.full(FPS // 2, top)
    return np.concatenate([np.full(FPS, top), *([rep, rest] * reps), rest])


def side_view(
    knee_deg: np.ndarray, shoulder_offset: float = 0.05, noise: float = 0, trunk: float = 0.4
) -> PoseSequence:
    """Cổ chân đứng yên; cẳng chân, đùi, thân gập theo góc gối. Đơn vị là chiều cao ảnh.

    trunk là tỉ lệ gập thân: 0,4 giống squat, trên 1 giống động tác cúi nhặt đồ.
    """
    shin, thigh, torso = 0.2, 0.2, 0.25
    bend = np.radians(180 - knee_deg)
    shin_lean, thigh_lean, trunk_lean = bend * 0.35, bend * 0.65, bend * trunk

    def step(origin: np.ndarray, length: float, angle: np.ndarray, forward: int) -> np.ndarray:
        moved: np.ndarray = origin + length * np.stack(
            [forward * np.sin(angle), -np.cos(angle)], axis=1
        )
        return moved

    ankle = np.tile([0.5, 0.9], (len(knee_deg), 1))
    knee = step(ankle, shin, shin_lean, 1)
    hip = step(knee, thigh, thigh_lean, -1)
    shoulder = step(hip, torso, trunk_lean, 1)

    points = np.tile(hip[:, None], (1, LANDMARK_COUNT, 1))
    for (left, right), joint in {
        (11, 12): shoulder,
        (23, 24): hip,
        (25, 26): knee,
        (27, 28): ankle,
    }.items():
        points[:, left] = joint
        points[:, right] = joint
    points[:, 12, 0] += shoulder_offset
    points += np.random.default_rng(0).normal(0, noise, points.shape)
    visibility = np.full((len(knee_deg), LANDMARK_COUNT), 0.95)
    visibility[:, [12, 24, 26, 28]] = 0.6  # nửa người phía xa camera
    return PoseSequence(np.arange(len(knee_deg)) / FPS, points, visibility)
