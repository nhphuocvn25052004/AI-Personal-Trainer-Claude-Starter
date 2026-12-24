"""Công cụ gắn nhãn: cắt frame, lưu nhãn và từ chối dữ liệu sai."""

import http.client
import json
from collections.abc import Iterator
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from typing import Any

import cv2
import numpy as np
import pytest

from scripts import label_pose

COMPLETE = {name: {"state": "visible", "x": 0.25, "y": 0.5} for name in label_pose.JOINTS}


@pytest.fixture
def store(tmp_path: Path) -> label_pose.Store:
    for name in ("a", "b"):
        path = tmp_path / "videos" / "squat" / f"{name}.mp4"
        path.parent.mkdir(parents=True, exist_ok=True)
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter.fourcc(*"mp4v"), 10.0, (64, 48))
        for i in range(20):
            writer.write(np.full((48, 64, 3), i * 10, dtype=np.uint8))
        writer.release()
    result = label_pose.Store(tmp_path / "out")
    frames = label_pose.extract_frames(tmp_path / "videos", "squat", 2, result.frames_dir)
    result.save(label_pose.LabelFile(frames=frames))
    return result


@pytest.fixture
def port(store: label_pose.Store) -> Iterator[int]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), label_pose.make_handler(store))
    Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_address[1]
    server.shutdown()
    server.server_close()


def send(port: int, method: str, path: str, body: Any = None, **headers: str) -> tuple[int, bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    data = None if body is None else json.dumps(body)
    connection.request(method, path, data, {"Content-Type": "application/json", **headers})
    response = connection.getresponse()
    result = response.status, response.read()
    connection.close()
    return result


def test_frames_are_evenly_spaced_and_cover_every_video_first(store: label_pose.Store) -> None:
    frames = store.load().frames
    assert [(f.video, f.frame_index) for f in frames] == [
        ("squat/a.mp4", 5),
        ("squat/b.mp4", 5),
        ("squat/a.mp4", 15),
        ("squat/b.mp4", 15),
    ]
    image = cv2.imread(str(store.frames_dir / f"{frames[2].id}.jpg"))
    assert image is not None and abs(float(image.mean()) - 150) < 8


def test_label_is_saved_and_survives_reload(store: label_pose.Store, port: int) -> None:
    frame = store.load().frames[1]
    joints = {**COMPLETE, "left_hip": {"state": "unknown"}}
    assert send(port, "POST", "/api/labels", {"id": frame.id, "joints": joints})[0] == 204
    saved = store.load().frames
    assert saved[1].joints["left_hip"].state == "unknown"
    assert saved[1].joints["left_knee"].x == 0.25
    assert not saved[0].joints


@pytest.mark.parametrize(
    "joints",
    [
        {"left_hip": COMPLETE["left_hip"]},
        {**COMPLETE, "left_hip": {"state": "visible"}},
        {**COMPLETE, "left_hip": {"state": "visible", "x": 1.5, "y": 0.5}},
    ],
)
def test_incomplete_or_invalid_label_is_rejected(
    store: label_pose.Store, port: int, joints: dict[str, Any]
) -> None:
    frame = store.load().frames[0]
    assert send(port, "POST", "/api/labels", {"id": frame.id, "joints": joints})[0] == 422
    assert not store.load().frames[0].joints


def test_only_known_frames_and_local_hosts_are_served(port: int) -> None:
    assert send(port, "GET", "/frames/0")[0] == 200
    assert send(port, "GET", "/frames/99")[0] == 404
    assert send(port, "GET", "/frames/../labels.json")[0] == 404
    assert send(port, "GET", "/frames/0", Host="evil.example")[0] == 403
    form = {"Content-Type": "text/plain"}
    assert send(port, "POST", "/api/labels", {}, **form)[0] == 403
