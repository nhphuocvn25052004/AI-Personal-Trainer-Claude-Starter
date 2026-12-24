"""Công cụ gắn nhãn khớp bằng tay, chạy trong trình duyệt trên chính máy này.

    python scripts/label_pose.py            # rồi mở http://localhost:15180

Lần đầu, script cắt frame từ video squat của dataset Kaggle. Nhãn lưu sau mỗi frame vào
labels.json; chạy lại thì làm tiếp. Trang không hiện dự đoán của model để không làm lệch người chấm.
"""

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from typing import Annotated, Any, Literal

import cv2
from pydantic import BaseModel, Field, ValidationError, model_validator

SERVICE_ROOT = Path(__file__).parents[1]
DATASET = SERVICE_ROOT / "data" / "external" / "kaggle_workout" / "extracted"
OUTPUT = SERVICE_ROOT / "data" / "annotations" / "squat_joints"
PAGE = Path(__file__).with_suffix(".html")
VIDEO_SUFFIXES = {".mp4", ".mov"}

# Các khớp mà app/pipeline/squat.py dùng. Trái/phải là của người trong hình.
JOINTS = tuple(f"{s}_{j}" for s in ("left", "right") for j in ("shoulder", "hip", "knee", "ankle"))


class Joint(BaseModel):
    """visible: thấy rõ; occluded: bị che nhưng suy ra được vị trí; unknown: không xác định."""

    state: Literal["visible", "occluded", "unknown"]
    x: Annotated[float, Field(ge=0, le=1)] | None = None
    y: Annotated[float, Field(ge=0, le=1)] | None = None

    @model_validator(mode="after")
    def _position(self) -> "Joint":
        if (self.x is None or self.y is None) != (self.state == "unknown"):
            raise ValueError("position is required unless the joint is unknown")
        return self


class Frame(BaseModel):
    id: str
    video: str
    frame_index: int  # đếm từ 0 theo thứ tự giải mã, khớp với cột frame trong CSV landmark
    timestamp_ms: int
    width: int
    height: int
    joints: dict[str, Joint] = {}


class LabelFile(BaseModel):
    schema_version: Literal[1] = 1
    joints: tuple[str, ...] = JOINTS
    frames: list[Frame]


class LabelRequest(BaseModel):
    id: str
    joints: dict[str, Joint]

    @model_validator(mode="after")
    def _complete(self) -> "LabelRequest":
        if set(self.joints) != set(JOINTS):
            raise ValueError("all joints must be labeled")
        return self


def extract_frames(root: Path, exercise: str, per_video: int, frames_dir: Path) -> list[Frame]:
    """Lấy frame cách đều trong mỗi video, không chọn theo nội dung hay theo kết quả model."""
    videos = sorted(p for p in (root / exercise).glob("*") if p.suffix.lower() in VIDEO_SUFFIXES)
    frames_dir.mkdir(parents=True, exist_ok=True)
    rounds: list[list[Frame]] = [[] for _ in range(per_video)]
    for path in videos:
        capture = cv2.VideoCapture(str(path))
        total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        wanted = {int((k + 0.5) * total / per_video): k for k in range(per_video)}
        index = 0
        # Giải mã tuần tự: nhảy tới frame bằng CAP_PROP_POS_FRAMES có thể lệch vài frame.
        while capture.grab():
            if index in wanted:
                ok, image = capture.retrieve()
                if ok:
                    name = f"{path.stem}_{path.suffix[1:].lower()}_{index:05d}"
                    cv2.imwrite(
                        str(frames_dir / f"{name}.jpg"), image, [cv2.IMWRITE_JPEG_QUALITY, 95]
                    )
                    rounds[wanted[index]].append(
                        Frame(
                            id=name,
                            video=path.relative_to(root).as_posix(),
                            frame_index=index,
                            timestamp_ms=max(round(capture.get(cv2.CAP_PROP_POS_MSEC)), 0),
                            width=image.shape[1],
                            height=image.shape[0],
                        )
                    )
            index += 1
        capture.release()
    # Đi hết một frame của mọi video rồi mới sang frame kế, nên làm dở vẫn phủ đủ các video.
    return [frame for group in rounds for frame in group]


class Store:
    def __init__(self, directory: Path) -> None:
        self.frames_dir = directory / "frames"
        self._path = directory / "labels.json"
        self._lock = Lock()

    def exists(self) -> bool:
        return self._path.is_file()

    def load(self) -> LabelFile:
        return LabelFile.model_validate_json(self._path.read_bytes())

    def save(self, labels: LabelFile) -> None:
        # Ghi file tạm rồi đổi tên: tắt máy giữa chừng không làm mất nhãn đã có.
        partial = self._path.with_suffix(".part")
        text = json.dumps(labels.model_dump(mode="json", exclude_none=True), indent=1)
        partial.write_text(text + "\n", encoding="utf-8")
        partial.replace(self._path)

    def label(self, request: LabelRequest) -> bool:
        with self._lock:
            labels = self.load()
            for frame in labels.frames:
                if frame.id == request.id:
                    frame.joints = request.joints
                    self.save(labels)
                    return True
        return False


def make_handler(store: Store) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, status: int, body: bytes = b"", kind: str = "application/json") -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _local(self) -> bool:
            # Chặn trang web khác trỏ tên miền của họ về máy này để đọc ảnh.
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            return host in ("localhost", "127.0.0.1")

        def do_GET(self) -> None:
            if not self._local():
                self._reply(403)
            elif self.path == "/":
                self._reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/labels":
                self._reply(200, store.load().model_dump_json(exclude_none=True).encode())
            elif self.path.startswith("/frames/"):
                # Chỉ phục vụ frame có trong danh sách, không ghép đường dẫn từ request.
                known = {f"/frames/{i}": f.id for i, f in enumerate(store.load().frames)}
                name = known.get(self.path)
                file = store.frames_dir / f"{name}.jpg"
                if name and file.is_file():
                    self._reply(200, file.read_bytes(), "image/jpeg")
                else:
                    self._reply(404)
            else:
                self._reply(404)

        def do_POST(self) -> None:
            # Trang khác không gửi được JSON tới đây nếu chưa được CORS cho phép.
            json_body = self.headers.get("Content-Type") == "application/json"
            if not self._local() or not json_body or self.path != "/api/labels":
                self._reply(403)
                return
            length = min(int(self.headers.get("Content-Length") or 0), 10_000)
            try:
                request = LabelRequest.model_validate_json(self.rfile.read(length))
            except ValidationError:
                self._reply(422)
                return
            self._reply(204 if store.label(request) else 404)

        def log_message(self, format: str, *args: Any) -> None:
            pass

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description="Gắn nhãn khớp bằng tay")
    parser.add_argument("--root", type=Path, default=DATASET)
    parser.add_argument("--exercise", default="squat")
    parser.add_argument("--per-video", type=int, default=4)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--port", type=int, default=15180)
    args = parser.parse_args()
    store = Store(args.output)
    if not store.exists():
        print("Đang cắt frame từ video...", flush=True)
        frames = extract_frames(args.root, args.exercise, args.per_video, store.frames_dir)
        if not frames:
            print(f"error: no video in {args.root / args.exercise}", file=sys.stderr)
            return 1
        store.save(LabelFile(frames=frames))
    labels = store.load()
    done = sum(bool(f.joints) for f in labels.frames)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(store))
    print(f"{done}/{len(labels.frames)} frame đã có nhãn. Mở http://localhost:{args.port}")
    print("Nhấn Ctrl+C để dừng.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
