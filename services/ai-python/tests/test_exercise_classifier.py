import numpy as np
import pytest

from scripts.train_exercise_classifier import (
    WINDOW,
    fill_missing,
    frame_channels,
    make_windows,
    score,
    source_groups,
)


def sequence(frames: int, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    return rng.uniform(50, 400, (frames, 33, 4)), rng.normal(size=(frames, 33, 3))


def test_features_ignore_position_and_size() -> None:
    image, world = sequence(10)
    moved = image.copy()
    moved[..., :2] = image[..., :2] * 2 + 30
    np.testing.assert_allclose(
        frame_channels(image, world, False), frame_channels(moved, world, False)
    )


def test_mirror_matches_a_flipped_person() -> None:
    image, world = sequence(10)
    swap = np.arange(33)
    for left in (11, 13, 15, 23, 25, 27):
        swap[[left, left + 1]] = left + 1, left
    flipped_image, flipped_world = image[:, swap].copy(), world[:, swap].copy()
    flipped_image[..., 0] = 640 - flipped_image[..., 0]
    flipped_world[..., 0] *= -1
    np.testing.assert_allclose(
        frame_channels(image, world, True), frame_channels(flipped_image, flipped_world, False)
    )


def test_missing_frames_are_interpolated() -> None:
    values = np.arange(5, dtype=float)[:, None, None] * np.ones((5, 2, 2))
    broken = values.copy()
    broken[2] = np.nan
    np.testing.assert_allclose(fill_missing(broken), values)


@pytest.mark.parametrize("problem", ["no person", "too short"])
def test_unusable_video_gives_no_window(problem: str) -> None:
    good, bad = sequence(WINDOW), sequence(3 if problem == "too short" else WINDOW, seed=1)
    if problem == "no person":
        bad[0][:20] = np.nan
    windows = make_windows([good[0], bad[0]], [good[1], bad[1]], False)
    assert windows.video.tolist() == [0]
    assert np.isfinite(windows.frames).all() and np.isfinite(windows.stats).all()


def test_clips_sharing_a_frame_are_grouped() -> None:
    thumbs = np.random.default_rng(0).integers(0, 255, (3, 5, 32, 32, 3), dtype=np.uint8)
    thumbs[2, 4] = thumbs[0, 1]
    groups = source_groups(thumbs)
    assert groups[0] == groups[2] != groups[1]


def test_unanswered_video_counts_as_wrong() -> None:
    result = score(np.array([0, 1]), np.array([[0.0, 0.0], [0.1, 0.9]]))
    assert result["accuracy"] == 0.5 and result["coverage"] == 0.5
