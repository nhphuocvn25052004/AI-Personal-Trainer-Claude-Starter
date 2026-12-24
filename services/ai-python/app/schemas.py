"""Kiểu dữ liệu trả về, khớp packages/contracts/openapi/ai-service.yaml."""

from typing import Literal

import numpy as np
from pydantic import BaseModel

from app.pipeline import squat
from app.pipeline.pose import PoseSequence


class VideoInfo(BaseModel):
    duration_s: float
    frames_analyzed: int
    frames_with_pose: int


class RepResult(BaseModel):
    index: int
    start_s: float
    bottom_s: float
    end_s: float
    min_knee_angle_deg: float
    min_hip_angle_deg: float
    max_trunk_lean_deg: float
    knee_rom_deg: float
    end_knee_angle_deg: float
    reached_parallel: bool


class Summary(BaseModel):
    mean_min_knee_angle_deg: float
    mean_knee_rom_deg: float
    mean_max_trunk_lean_deg: float


class Observation(BaseModel):
    code: Literal["depth_above_parallel", "incomplete_extension"]
    rep_indexes: list[int]


class AnalysisResult(BaseModel):
    exercise: Literal["squat"] = "squat"
    status: Literal["completed", "insufficient_data"]
    reason: squat.Reason | None
    pipeline_version: str = squat.PIPELINE_VERSION
    video: VideoInfo
    movement: Literal["squat", "unknown"]
    view: squat.View
    rep_count: int
    reps: list[RepResult]
    summary: Summary | None
    observations: list[Observation]
    # Cần góc quay khác, cảm biến khác hoặc dữ liệu gắn nhãn; xem SQUAT_ANALYSIS.md.
    not_assessed: list[Literal["knee_valgus", "heel_rise", "lumbar_flexion"]] = [
        "knee_valgus",
        "heel_rise",
        "lumbar_flexion",
    ]


def build_result(poses: PoseSequence, analysis: squat.SquatAnalysis) -> AnalysisResult:
    reps = [
        RepResult(
            index=i,
            **{k: v if isinstance(v, bool) else round(v, 2) for k, v in vars(rep).items()},
        )
        for i, rep in enumerate(analysis.reps, start=1)
    ]
    shallow = [r.index for r in reps if not r.reached_parallel]
    bent = [r.index for r in reps if r.end_knee_angle_deg < squat.FULL_EXTENSION_DEG]
    observations = []
    if shallow:
        observations.append(Observation(code="depth_above_parallel", rep_indexes=shallow))
    if bent:
        observations.append(Observation(code="incomplete_extension", rep_indexes=bent))

    def mean(field: str) -> float:
        return round(float(np.mean([getattr(r, field) for r in reps])), 1)

    return AnalysisResult(
        status="completed" if analysis.reason is None else "insufficient_data",
        reason=analysis.reason,
        video=VideoInfo(
            duration_s=round(float(poses.times[-1]), 2),
            frames_analyzed=len(poses.times),
            frames_with_pose=int((~np.isnan(poses.points[:, 0, 0])).sum()),
        ),
        movement="squat" if reps else "unknown",
        view=analysis.view,
        rep_count=len(reps),
        reps=reps,
        summary=Summary(
            mean_min_knee_angle_deg=mean("min_knee_angle_deg"),
            mean_knee_rom_deg=mean("knee_rom_deg"),
            mean_max_trunk_lean_deg=mean("max_trunk_lean_deg"),
        )
        if reps
        else None,
        observations=observations,
    )
