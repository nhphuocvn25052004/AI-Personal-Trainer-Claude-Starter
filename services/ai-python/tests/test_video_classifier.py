from pathlib import Path

import cv2
import numpy as np
import pytest

from scripts.train_video_classifier import CROP, FRAMES, SIZE, load_clip, read_manifest, to_batch


def write_video(path: Path, frames: int) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter.fourcc(*"mp4v"), 10, (64, 48))
    for index in range(frames):
        writer.write(np.full((48, 64, 3), index * 5, np.uint8))
    writer.release()


@pytest.mark.parametrize("frames", [3, 40])
def test_load_clip_always_returns_fixed_shape(tmp_path: Path, frames: int) -> None:
    write_video(tmp_path / "clip.mp4", frames)
    assert load_clip(tmp_path / "clip.mp4").shape == (FRAMES, SIZE, SIZE, 3)


def test_load_clip_rejects_unreadable_video(tmp_path: Path) -> None:
    (tmp_path / "broken.mp4").write_bytes(b"not a video")
    with pytest.raises(ValueError, match="cannot read"):
        load_clip(tmp_path / "broken.mp4")


def test_manifest_rejects_source_group_in_two_splits(tmp_path: Path) -> None:
    path = tmp_path / "split.csv"
    path.write_text("path,exercise,source_group,split,cv_fold\na,x,1,dev,0\nb,x,1,test,\n")
    with pytest.raises(ValueError, match="crosses splits"):
        read_manifest(path)


def test_batch_layout_and_random_crop() -> None:
    clips = np.zeros((2, FRAMES, SIZE, SIZE, 3), np.uint8)
    for rng in (None, np.random.default_rng(0)):
        assert to_batch(clips, rng, "cpu").shape == (2, 3, FRAMES, CROP, CROP)
