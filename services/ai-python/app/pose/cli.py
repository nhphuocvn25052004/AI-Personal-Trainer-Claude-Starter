"""Tham số dòng lệnh và cách báo lỗi dùng chung của các demo."""

import argparse
import json
import sys
from collections.abc import Callable
from pathlib import Path

from app.core.config import MODEL_TYPES
from app.pose.detector import PoseDetector, PoseModelError
from app.pose.drawing import DrawOptions
from app.pose.session import HELP, Outputs, run
from app.pose.sources import FrameSource, SourceError


def add_common_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--model", choices=MODEL_TYPES, default="lite")
    parser.add_argument("--debug", action="store_true", help="hiện bảng tọa độ 33 điểm")
    parser.add_argument("--labels", choices=["none", "id", "name"], default="none")
    parser.add_argument("--no-points", action="store_true")
    parser.add_argument("--no-bones", action="store_true")
    parser.add_argument("--output", type=Path, help="lưu video đã vẽ skeleton (.mp4)")
    parser.add_argument("--json", type=Path, help="lưu chuỗi landmark vào một file JSON")
    parser.add_argument("--json-dir", type=Path, help="lưu mỗi frame một file JSON")
    parser.add_argument("--max-frames", type=int, help="dừng sau số frame này")


def run_demo(
    args: argparse.Namespace, open_source: Callable[[], FrameSource], *, display: bool
) -> int:
    options = DrawOptions(not args.no_points, not args.no_bones, args.labels, args.debug)
    outputs = Outputs(display, args.output, args.json, args.json_dir)
    try:
        # Mở nguồn trước: camera hoặc video lỗi thì không phải chờ nạp model.
        with open_source() as source, PoseDetector(args.model, "video") as detector:
            if display:
                print(HELP, flush=True)
            print(json.dumps(run(source, detector, options, outputs, args.max_frames)))
    except (PoseModelError, SourceError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0
