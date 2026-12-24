import mediapipe as mp
import numpy as np
import pytest
from pydantic import ValidationError

from app.pose.drawing import DrawOptions, draw_pose, render
from app.pose.landmarks import CONNECTIONS, LANDMARK_NAMES, body_part
from app.pose.schemas import Landmark, PoseResult
from tests.pose_data import pose_result, raw


def test_names_and_connections_match_mediapipe() -> None:
    vision = mp.tasks.vision
    assert LANDMARK_NAMES == tuple(p.name.lower() for p in vision.PoseLandmark)
    ours = {frozenset(pair) for pairs in CONNECTIONS.values() for pair in pairs}
    theirs = {frozenset((c.start, c.end)) for c in vision.PoseLandmarksConnections.POSE_LANDMARKS}
    assert ours == theirs


def test_body_part_follows_the_name() -> None:
    for i, name in enumerate(LANDMARK_NAMES[13:23] + LANDMARK_NAMES[25:]):
        landmark_id = i + 13 if i < 10 else i + 15
        assert body_part(landmark_id).startswith(name.split("_")[0])
    assert {body_part(i) for i in (11, 12, 23, 24)} == {"torso"}


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), None])
def test_invalid_coordinate_becomes_null_and_unreliable(bad: float | None) -> None:
    point = Landmark.from_raw(3, raw(y=bad))
    assert (point.x, point.y, point.z, point.confidence) == (None, None, None, 0)
    assert not point.is_reliable(0)


def test_confidence_uses_the_weaker_signal() -> None:
    assert not Landmark.from_raw(0, raw(visibility=0.99, presence=0.2)).is_reliable()
    assert Landmark.from_raw(0, raw(visibility=0.6, presence=0.7)).is_reliable()
    assert Landmark.from_raw(0, raw(visibility=float("nan"), presence=None)).confidence == 0


def test_result_must_have_all_landmarks_in_order() -> None:
    fields = dict(pose_result())
    with pytest.raises(ValidationError):
        PoseResult(**{**fields, "landmarks": fields["landmarks"][:32]})
    with pytest.raises(ValidationError):
        PoseResult(**{**fields, "landmarks": fields["landmarks"][::-1]})
    with pytest.raises(ValidationError):
        PoseResult(**{**fields, "world_landmarks": ()})


def test_drawing_options() -> None:
    result = pose_result(raw(x=float("nan")), raw(x=1e9), raw(visibility=0.0, x=0.1))
    blank = np.zeros((480, 640, 3), dtype=np.uint8)

    off = blank.copy()
    draw_pose(off, result.landmarks, DrawOptions(points=False, bones=False))
    assert not off.any()

    drawn = blank.copy()
    draw_pose(drawn, result.landmarks, DrawOptions(labels="name"))
    assert drawn.any()

    frame = render(blank, result, DrawOptions())
    assert frame.shape == blank.shape and not blank.any(), "không được sửa ảnh gốc"
    debug = render(blank, result, DrawOptions(debug=True))
    assert debug.shape[1] > blank.shape[1]
    assert render(blank, pose_result(detected=False), DrawOptions(debug=True)).any()


def test_bone_to_unreliable_point_is_not_drawn() -> None:
    points = [raw(x=0.5, y=0.5) for _ in range(33)]
    points[25], points[27] = raw(x=0.1, y=0.2), raw(x=0.1, y=0.8, visibility=0.1)
    options = DrawOptions(points=False)
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    draw_pose(image, pose_result(*points).landmarks, options)
    assert not image[200:300, 60:68].any()

    points[27] = raw(x=0.1, y=0.8)
    draw_pose(image, pose_result(*points).landmarks, options)
    assert image[200:300, 60:68].any()
