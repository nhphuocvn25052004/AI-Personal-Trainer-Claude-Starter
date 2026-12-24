import numpy as np
import pytest

from app.pipeline.geometry import fill_gaps, joint_angle, lean_from_vertical
from app.pipeline.pose import PoseSequence
from app.pipeline.squat import analyze
from app.schemas import build_result
from tests.skeleton import FPS, side_view, squat_angles


def points(*xy: tuple[float, float]) -> list[np.ndarray]:
    return [np.array([p], dtype=float) for p in xy]


def test_joint_angle() -> None:
    assert joint_angle(*points((0, 1), (0, 0), (1, 0)))[0] == pytest.approx(90)
    assert joint_angle(*points((0, -1), (0, 0), (0, 1)))[0] == pytest.approx(180)
    assert np.isnan(joint_angle(*points((np.nan, 0), (0, 0), (1, 0)))[0])


def test_lean_from_vertical() -> None:
    assert lean_from_vertical(*points((0, 1), (0, 0)))[0] == pytest.approx(0)
    assert lean_from_vertical(*points((0, 1), (-1, 0)))[0] == pytest.approx(45)


def test_fill_gaps_only_fills_short_gaps() -> None:
    times = np.arange(8) / 10
    values = np.array([0, np.nan, 2, np.nan, np.nan, np.nan, np.nan, 7])
    filled = fill_gaps(times, values, max_gap_s=0.25)
    assert filled[1] == pytest.approx(1)
    assert np.isnan(filled[3:7]).all()


@pytest.mark.parametrize("reps", [1, 5, 12])
@pytest.mark.parametrize("noise", [0, 0.003])
def test_counts_reps(reps: int, noise: float) -> None:
    result = analyze(side_view(squat_angles(reps), noise=noise))
    assert result.reason is None
    assert len(result.reps) == reps


def test_measurements_match_known_motion() -> None:
    rep = analyze(side_view(squat_angles(1, bottom=80, top=175))).reps[0]
    assert rep.min_knee_angle_deg == pytest.approx(80, abs=2)
    assert rep.knee_rom_deg == pytest.approx(95, abs=3)
    assert rep.max_trunk_lean_deg == pytest.approx(40, abs=2)
    assert rep.start_s < rep.bottom_s < rep.end_s
    assert rep.bottom_s == pytest.approx(2.5, abs=0.15)


def test_depth_and_extension_observations() -> None:
    # Đùi nằm ngang khi góc nghiêng của đùi đạt 90°, tức góc gối khoảng 41,5° trong mô hình này.
    deep = side_view(squat_angles(2, bottom=35))
    assert build_result(deep, analyze(deep)).observations == []

    shallow = side_view(squat_angles(2, bottom=100, top=155))
    codes = {o.code: o.rep_indexes for o in build_result(shallow, analyze(shallow)).observations}
    assert codes == {"depth_above_parallel": [1, 2], "incomplete_extension": [1, 2]}


def test_standing_still_is_not_a_squat() -> None:
    result = analyze(side_view(np.full(FPS * 5, 175.0)))
    assert (result.reason, result.reps) == ("movement_not_recognized", [])


def test_small_knee_bends_are_ignored() -> None:
    assert analyze(side_view(squat_angles(3, bottom=145))).reps == []


def test_bending_to_pick_up_weight_is_not_a_squat() -> None:
    result = analyze(side_view(squat_angles(2, bottom=110), trunk=1.15))
    assert (result.reason, result.reps) == ("movement_not_recognized", [])


def test_walking_past_is_not_a_squat() -> None:
    poses = side_view(squat_angles(3))
    poses.points[..., 0] += np.linspace(0, 3, len(poses.times))[:, None]
    assert analyze(poses).reps == []


def test_video_starting_at_the_bottom_skips_partial_rep() -> None:
    angles = squat_angles(2)
    assert len(analyze(side_view(angles[round(2.5 * FPS) :])).reps) == 1


def test_front_view_is_refused() -> None:
    result = analyze(side_view(squat_angles(3), shoulder_offset=0.18))
    assert (result.reason, result.view, result.reps) == ("side_view_required", "not_side", [])


def test_low_visibility_is_refused() -> None:
    poses = side_view(squat_angles(3))
    poses.visibility[:, 25:29] = 0.2
    assert analyze(poses).reason == "low_visibility"


def test_no_person() -> None:
    poses = side_view(squat_angles(1))
    empty = PoseSequence(poses.times, poses.points * np.nan, poses.visibility * 0)
    result = build_result(empty, analyze(empty))
    assert (result.status, result.reason, result.summary) == (
        "insufficient_data",
        "no_person",
        None,
    )


def test_short_dropout_keeps_count_long_dropout_drops_rep() -> None:
    def drop(start_s: float, length_s: float) -> int:
        poses = side_view(squat_angles(3))
        hidden = slice(round(start_s * FPS), round((start_s + length_s) * FPS))
        poses.points[hidden] = np.nan
        poses.visibility[hidden] = 0
        return len(analyze(poses).reps)

    assert drop(2.4, 0.2) == 3
    assert drop(2.0, 1.2) == 2
