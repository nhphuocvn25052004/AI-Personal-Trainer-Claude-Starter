"""Phân tích squat theo luật hình học trên keypoints 2D (baseline, không dùng mô hình học máy).

Định nghĩa, nguồn và giới hạn của từng ngưỡng nằm ở docs/architecture/SQUAT_ANALYSIS.md.
"""

from dataclasses import dataclass
from typing import Literal

import numpy as np

from app.pipeline.geometry import fill_gaps, joint_angle, lean_from_vertical, smooth
from app.pipeline.pose import FloatArray, PoseSequence

PIPELINE_VERSION = "squat-rules-0.1.0"

# Chỉ số landmark của MediaPipe Pose: (trái, phải).
SHOULDER, HIP, KNEE, ANKLE = (11, 12), (23, 24), (25, 26), (27, 28)

MIN_VISIBILITY = 0.5
MIN_USABLE_RATIO = 0.6
MAX_GAP_S = 0.4
# Bề ngang vai chia chiều dài thân: gần 0 khi quay nghiêng hẳn, khoảng 0,7 khi quay chính diện.
MAX_SIDE_VIEW_RATIO = 0.45

DESCENT_KNEE_DEG = 140.0
ASCENT_KNEE_DEG = 150.0
MIN_KNEE_ROM_DEG = 35.0
MIN_HIP_ROM_DEG = 25.0
MIN_HIP_DROP = 0.2  # theo chiều dài thân
MAX_ANKLE_TRAVEL = 0.4  # theo chiều dài thân
MAX_TRUNK_LEAN_DEG = 65.0  # nghiêng hơn mức này là cúi gập hông (nhặt tạ), không phải squat
MIN_REP_S, MAX_REP_S = 0.5, 12.0
FULL_EXTENSION_DEG = 160.0
SETTLE_S = 1.5

Reason = Literal["no_person", "low_visibility", "side_view_required", "movement_not_recognized"]
View = Literal["side", "not_side", "unknown"]


@dataclass(frozen=True)
class Rep:
    start_s: float
    bottom_s: float
    end_s: float
    min_knee_angle_deg: float
    min_hip_angle_deg: float
    max_trunk_lean_deg: float
    knee_rom_deg: float
    end_knee_angle_deg: float
    reached_parallel: bool


@dataclass(frozen=True)
class SquatAnalysis:
    reason: Reason | None
    view: View
    reps: list[Rep]


@dataclass(frozen=True)
class _Signals:
    times: FloatArray
    knee: FloatArray
    hip: FloatArray
    trunk: FloatArray
    hip_height: FloatArray  # độ cao hông so với gối, theo chiều dài thân; âm là hông thấp hơn gối
    hip_y: FloatArray
    ankle_x: FloatArray


def analyze(poses: PoseSequence) -> SquatAnalysis:
    seen = ~np.isnan(poses.points[:, 0, 0])
    if seen.mean() < 0.2:
        return SquatAnalysis("no_person", "unknown", [])

    points = np.where(poses.visibility[..., None] >= MIN_VISIBILITY, poses.points, np.nan)
    side = _clearer_side(poses.visibility[seen])
    joints = [points[:, pair[side]] for pair in (SHOULDER, HIP, KNEE, ANKLE)]
    usable = ~np.isnan(np.stack(joints)).any(axis=(0, 2))
    if usable.mean() < MIN_USABLE_RATIO:
        return SquatAnalysis("low_visibility", "unknown", [])

    torso = float(np.nanmedian(np.linalg.norm(joints[0] - joints[1], axis=1)))
    # Vai bên khuất thường có visibility thấp nhưng vị trí vẫn đủ để ước lượng hướng nhìn.
    raw_shoulders = poses.points[:, list(SHOULDER), 0]
    if float(np.nanmedian(np.abs(raw_shoulders[:, 0] - raw_shoulders[:, 1]))) / torso > (
        MAX_SIDE_VIEW_RATIO
    ):
        return SquatAnalysis("side_view_required", "not_side", [])

    reps = _find_reps(_signals(poses.times, joints, torso))
    return SquatAnalysis(None if reps else "movement_not_recognized", "side", reps)


def _clearer_side(visibility: FloatArray) -> int:
    columns = np.array([SHOULDER, HIP, KNEE, ANKLE])
    return int(np.argmax([visibility[:, columns[:, s]].mean() for s in (0, 1)]))


def _signals(times: FloatArray, joints: list[FloatArray], torso: float) -> _Signals:
    shoulder, hip, knee, ankle = joints

    def clean(values: FloatArray) -> FloatArray:
        return smooth(fill_gaps(times, values, MAX_GAP_S))

    def clean_angle(values: FloatArray) -> FloatArray:
        # Bộ lọc làm trơn có thể vượt nhẹ khỏi miền giá trị của góc.
        return np.clip(clean(values), 0, 180)

    return _Signals(
        times=times,
        knee=clean_angle(joint_angle(hip, knee, ankle)),
        hip=clean_angle(joint_angle(shoulder, hip, knee)),
        trunk=clean_angle(lean_from_vertical(hip, shoulder)),
        hip_height=clean((knee[:, 1] - hip[:, 1]) / torso),
        hip_y=clean(hip[:, 1] / torso),
        ankle_x=clean(ankle[:, 0] / torso),
    )


def _find_reps(s: _Signals) -> list[Rep]:
    """Đếm bằng máy trạng thái có trễ: xuống dưới DESCENT rồi lên lại trên ASCENT là một lần."""
    crossings: list[tuple[int, int]] = []
    down: int | None = None
    for i, angle in enumerate(s.knee):
        if np.isnan(angle):
            down = None  # mất dấu giữa chừng: không đoán phần bị thiếu
        elif down is None:
            # Phải thấy lúc đang đứng ngay trước đó, tránh tính video bắt đầu ở tư thế ngồi.
            if angle < DESCENT_KNEE_DEG and i > 0 and s.knee[i - 1] >= DESCENT_KNEE_DEG:
                down = i
        elif angle > ASCENT_KNEE_DEG:
            crossings.append((down, i))
            down = None

    reps = []
    for n, (descent, ascent) in enumerate(crossings):
        lower = crossings[n - 1][1] if n else 0
        upper = crossings[n + 1][0] if n + 1 < len(crossings) else len(s.knee)
        rep = _measure(s, lower, descent, ascent, upper)
        if rep is not None:
            reps.append(rep)
    return reps


def _measure(s: _Signals, lower: int, descent: int, ascent: int, upper: int) -> Rep | None:
    before = np.arange(lower, descent)
    before = before[s.times[before] >= s.times[descent] - SETTLE_S]
    after = np.arange(ascent, upper)
    after = after[s.times[after] <= s.times[ascent] + SETTLE_S]
    top_before = np.nanmax(s.knee[before])
    top_after = np.nanmax(s.knee[after])
    start = int(before[s.knee[before] >= top_before - 5][-1])
    end = int(after[s.knee[after] >= top_after - 5][0])

    window = slice(start, end + 1)
    bottom = start + int(np.nanargmin(s.knee[window]))
    min_knee = float(s.knee[bottom])
    knee_rom = float(min(top_before, top_after)) - min_knee
    is_squat = (
        knee_rom >= MIN_KNEE_ROM_DEG
        and MIN_REP_S <= s.times[end] - s.times[start] <= MAX_REP_S
        and np.nanmax(s.hip[window]) - np.nanmin(s.hip[window]) >= MIN_HIP_ROM_DEG
        and np.nanmax(s.hip_y[window]) - s.hip_y[start] >= MIN_HIP_DROP
        and np.nanmax(s.trunk[window]) <= MAX_TRUNK_LEAN_DEG
        and np.nanmax(s.ankle_x[window]) - np.nanmin(s.ankle_x[window]) <= MAX_ANKLE_TRAVEL
    )
    if not is_squat:
        return None
    return Rep(
        start_s=float(s.times[start]),
        bottom_s=float(s.times[bottom]),
        end_s=float(s.times[end]),
        min_knee_angle_deg=min_knee,
        min_hip_angle_deg=float(np.nanmin(s.hip[window])),
        max_trunk_lean_deg=float(np.nanmax(s.trunk[window])),
        knee_rom_deg=knee_rom,
        end_knee_angle_deg=float(top_after),
        reached_parallel=bool(np.nanmin(s.hip_height[window]) <= 0),
    )
