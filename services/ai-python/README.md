# AI service

Hai phần: HTTP API phân tích squat (`app/main.py`, `app/pipeline`) và module pose estimation dùng lại được (`app/pose`). Tài liệu này nói về module pose. Thiết kế: [POSE_ESTIMATION.md](../../docs/architecture/POSE_ESTIMATION.md).

## Cài đặt

Trên WSL hoặc Linux, từ thư mục `services/ai-python`:

```bash
sudo apt install -y libgles2                  # MediaPipe cần, chỉ một lần
uv sync --extra cu132                         # máy không có GPU NVIDIA: --extra cpu
source .venv/bin/activate
python scripts/download_pose_model.py lite    # hoặc: lite full heavy, all
```

Model nằm trong `data/models/` và không được commit. Script tải từ link trong [tài liệu chính thức](https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker), kiểm tra kích thước và SHA-256.

| Model | Dung lượng |
|---|---|
| lite | 5,8 MB |
| full | 9,4 MB |
| heavy | 30,7 MB |

## Demo video

```bash
python scripts/video_demo.py --input data/samples/squat.mp4 --model lite
python scripts/video_demo.py --input data/samples/squat.mp4 --no-display --output data/outputs/out.mp4 --json data/outputs/out.json
```

`data/samples/` không nằm trong Git; hãy đặt video của bạn vào đó.

## Demo webcam

```bash
python scripts/webcam_demo.py --camera 0 --model lite
```

WSL2 mặc định **không thấy webcam** của máy Windows, và lệnh trên sẽ báo `cannot open camera 0`. Cách đơn giản nhất là chạy bằng PowerShell trên Windows, không cần tạo virtual environment:

```powershell
winget install astral-sh.uv        # một lần, rồi mở lại PowerShell
pushd \\wsl.localhost\Ubuntu\home\<user>\AI-Personal-Trainer-Claude-Starter\services\ai-python
uv run --no-project --python 3.13 --with-requirements requirements.txt python scripts/webcam_demo.py --camera 0 --model lite
```

Đã kiểm tra các thư viện trong `requirements.txt` có bản cho Windows; **chưa chạy thử trên webcam thật**.

## Phím và tùy chọn

| Phím | Tùy chọn | Tác dụng |
|---|---|---|
| Q | | Thoát (hoặc đóng cửa sổ) |
| D | `--debug` | Bảng tọa độ và độ tin cậy của 33 điểm |
| P | `--no-points` | Bật/tắt điểm khớp |
| B | `--no-bones` | Bật/tắt đường xương |
| L | `--labels none\|id\|name` | Nhãn điểm |
| | `--output`, `--json`, `--json-dir` | Lưu video, chuỗi landmark, từng frame |
| | `--width`, `--height` | Độ phân giải webcam (mặc định 1280×720) |
| | `--max-frames` | Dừng sớm |

Màu: tay trái cam, tay phải xanh lơ, chân trái đỏ, chân phải xanh lá, thân trắng, mặt xám. Trái và phải là của người trong hình. Điểm vẽ rỗng là điểm có độ tin cậy dưới 0,5.

`Display FPS` là tốc độ cả vòng lặp, bị giới hạn bởi camera; `Inference` là riêng thời gian nhận diện.

Video và JSON đầu ra là dữ liệu cá nhân của người trong hình. Lưu trong `data/` để Git bỏ qua.

## So sánh model

```bash
python scripts/compare_models.py --input data/samples/squat.mp4 --models lite full heavy
```

In một dòng JSON cho mỗi model. `inference_fps` chỉ tính nhận diện, `end_to_end_fps` gồm cả giải mã video. Kết quả nói về tốc độ và tỉ lệ có nhận diện, **không nói model nào chính xác hơn**.

## Kiểm thử trên dataset Kaggle

Dataset: [Workout/Exercises Video](https://www.kaggle.com/datasets/hasyimabdillah/workoutfitness-video) của Hasyim Abdillah, CC BY-NC-SA 4.0. Phần lớn video lấy từ YouTube: chỉ dùng nội bộ, không đăng lại. Cần khoảng 10 GB trống và Kaggle CLI đã đăng nhập.

```bash
D=data/external/kaggle_workout
kaggle datasets download -d hasyimabdillah/workoutfitness-video -p $D/raw   # bị ngắt thì chạy lại để tải tiếp
python -m zipfile -e $D/raw/workoutfitness-video.zip $D/extracted
python scripts/audit_kaggle_dataset.py --workers 6                         # khoảng 2 phút
python scripts/test_pose_on_kaggle.py --per-exercise 8                     # ba model, khoảng 10 phút
```

Thêm ca khó bằng `--extra "<đường dẫn trong dataset_audit.json>" ...`; nhóm này được tính riêng. Lần chạy đã báo cáo dùng:

```bash
python scripts/test_pose_on_kaggle.py --per-exercise 8 --extra \
  "romanian deadlift/romanian deadlift_6.mp4" "deadlift/deadlift_12.mp4" \
  "russian twist/russian twist_2.mp4" "bench press/bench press_50.mp4" \
  "lat pulldown/lat pulldown_6.mp4" "leg extension/leg extension_14.mp4" \
  "barbell biceps curl/barbell biceps curl_41.mp4" "decline bench press/dbp_12.mp4"
```

Đầu ra trong `data/processed/pose_landmarks/`: `json/`, `csv/`, `annotated_videos/` và `reports/`. Chạy lại sẽ ghi đè `reports/`, kể cả phần quan sát viết tay trong `summary.md`; bản lưu trong Git là [báo cáo thí nghiệm](../../research/experiments/2026-12-24-kaggle-pose-landmarker.md).

## Gắn nhãn khớp bằng tay

```bash
python scripts/label_pose.py     # rồi mở http://localhost:15180
```

116 frame, 4 frame cách đều từ mỗi video squat của dataset Kaggle; mỗi frame 8 khớp mà bộ phân tích squat dùng. Trang không hiện dự đoán của model để không làm lệch người chấm. Dừng lúc nào cũng được, chạy lại thì làm tiếp.

Nhãn nằm ở `data/annotations/squat_joints/labels.json`. Thư mục này **không nằm trong Git**, nên hãy tự sao lưu.

`labels_claude.json` cùng thư mục là nhãn do AI chấm bằng mắt, **không phải ground truth của người**: 104 frame có nhãn, 12 frame chia đôi màn hình (`squat_21`, `squat_22`, `squat_25`) bị loại và ghi trong `excluded_frames`. Công cụ trên không đọc hay sửa file này.

Hai bộ nhãn AI khác, cũng không phải ground truth và không nằm trong Git: `data/annotations/pose33/labels_claude.json` (33 điểm MediaPipe, 1 frame cho mỗi bài trong 22 bài) và `data/annotations/form_scores/form_scores_claude.csv` (điểm kỹ thuật theo tiêu chí nháp, 1 video mỗi bài).

## Dùng trong code

```python
from app.pose import PoseDetector

with PoseDetector(model_type="lite") as detector:
    result = detector.detect(rgb_image)  # ảnh RGB; ảnh OpenCV phải đổi từ BGR

if result.pose_detected:
    knee = result.landmarks[25]
    if knee.is_reliable():
        print(knee.name, knee.x, knee.y)
```

Video hoặc webcam: tạo một `PoseDetector(running_mode="video")` và gọi `detect_video(rgb, timestamp_ms)` cho từng frame.

## Định dạng JSON

`--json` ghi `{"schema_version": 1, "source", "model", "source_fps", "frames": [...]}`; đọc lại bằng `app.pose.serializer.load_recording`. Mỗi frame, cũng là nội dung một file của `--json-dir`:

```json
{
  "timestamp_ms": 3333, "image_width": 640, "image_height": 480, "inference_ms": 10.4,
  "landmarks": [
    {"id": 0, "name": "nose", "x": 0.51413, "y": 0.494708, "z": 0.177812, "visibility": 0.999506, "presence": 0.999895}
  ],
  "world_landmarks": [],
  "pose_detected": true, "landmark_count": 33
}
```

(Ví dụ rút gọn: khi có người, cả `landmarks` và `world_landmarks` luôn đủ 33 điểm; khi không có, cả hai rỗng.)

| Trường | Ý nghĩa |
|---|---|
| `landmarks[].x`, `y` | Chia cho chiều rộng, chiều cao ảnh; có thể ngoài [0, 1] khi điểm ra ngoài khung |
| `landmarks[].z` | Độ sâu tương đối so với hông, âm là gần camera hơn |
| `world_landmarks` | Ước lượng 3D của mô hình, tính bằng mét, gốc giữa hông. **Không phải phép đo đã hiệu chuẩn** |
| `visibility`, `presence` | Xác suất điểm không bị che và nằm trong khung |

Tọa độ không hợp lệ được ghi là `null` kèm độ tin cậy 0; file không bao giờ chứa NaN hay Infinity.

## Kiểm thử

```bash
ruff check . && ruff format --check . && mypy && pytest
POSE_TEST_IMAGE=/đường/dẫn/ảnh-toàn-thân.jpg pytest tests/test_detector.py
```

Repo không chứa ảnh người, nên thiếu `POSE_TEST_IMAGE` thì test nhận diện 33 điểm trên người thật bị bỏ qua.
