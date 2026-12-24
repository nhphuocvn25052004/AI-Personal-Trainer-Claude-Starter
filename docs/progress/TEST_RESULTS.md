# Kết quả kiểm thử

## Pose Landmarker trên dataset Kaggle — 2026-12-24

| Phần | Lệnh | Kết quả |
|---|---|---|
| Lint, format, kiểu | `ruff check .`, `ruff format --check .`, `mypy` | Đạt |
| Test | `pytest` | 83 đạt, 1 bỏ qua (cần `POSE_TEST_IMAGE`) |
| Dataset | `python scripts/audit_kaggle_dataset.py` | 652/652 video đọc được, 22 nhóm bài tập |
| Ba model | `python scripts/test_pose_on_kaggle.py ...` | 96/96 lượt chạy thành công trên 32 video |
| Đầu ra | Đối chiếu JSON, CSV và báo cáo | 96/96 khớp; mỗi frame có người đủ 33 landmark |

| Mẫu chính, 24 video | Lite | Full | Heavy |
|---|---|---|---|
| Tỉ lệ nhận diện | 99,44% | 99,76% | 99,76% |
| FPS suy luận | 86 | 64 | 21,5 |

**Tỉ lệ nhận diện không phải độ chính xác**: có video đạt 98–100% mà khung xương sai rõ rệt. Chi tiết, ca khó và hạn chế: [báo cáo thí nghiệm](../../research/experiments/2026-12-24-kaggle-pose-landmarker.md).

Chưa kiểm thử: sai số vị trí khớp (không có ground truth), 19 nhóm bài tập còn lại ngoài các ca khó, GPU.

## Khung xương trực tiếp trên Web (ADR 0004) — 2026-12-24

| Phần | Lệnh | Kết quả |
|---|---|---|
| Web | `typecheck`, `lint`, `format:check`, `npm test` | Đạt, 24/24 test |
| E2E trên Docker | `E2E_BASE_URL=... npx playwright test pose status`, camera giả không có người | 2/2 đạt |
| E2E trên Docker và trên `npm run dev` | Như trên, thêm `E2E_CAMERA_FILE` là video squat | Đạt ở cả hai |
| Khung xương so với Python | 7 hình có người, chụp từ camera giả | Khớp khi người đứng và ở 3 hình squat cuối; lúc nhặt tạ và ngay sau đó web bám nhầm |
| Ảnh hưởng tới video được quay | Quay cùng một đoạn 18 giây, có và không có khung xương, mỗi loại 2 lần | 553–554 và 550 frame, đều đếm 2 rep |

- Tốc độ trên i7-11800H, WSL2, Chromium headless, video 640×480, CPU: khoảng 13 lần nhận diện mỗi giây, trung vị 23–29 ms mỗi lần, trang vẫn giữ 60 khung hình mỗi giây. Một lần đo.
- Không có phản hồi nào từ máy chủ ngoài; kết nối gửi số liệu của MediaPipe bị CSP chặn.
- Các lần quay trên chuyển thẳng tới AI service, không ghi vào database.

Chưa kiểm thử: camera thật, Firefox, Safari, máy yếu, `e2e/training.spec.ts` (test này xóa toàn bộ dữ liệu).

## Module MediaPipe Pose Landmarker — 2026-12-24

| Phần | Lệnh | Kết quả |
|---|---|---|
| Lint, format, kiểu | `ruff check .`, `ruff format --check .`, `mypy .` | Đạt |
| Test | `POSE_TEST_IMAGE=... pytest` | 74/74 đạt, với `libGLESv2` lấy từ thư mục tạm |
| Pipeline squat có sẵn | So code cũ và mới trên 4 file video | Landmark giống hệt từng giá trị |
| Container AI build lại | 6 clip trong `squat-smoke.csv` | Như trước: 5, 6, 6 rep và 3 clip bị từ chối |
| Demo video | MP4 và AVI; có và không có cửa sổ (WSLg) | Chạy, xuất được video và JSON |

Tốc độ trên cùng một video 640×480, 465 frame (`scripts/compare_models.py`), CPU i7-11800H, WSL2, một lần chạy mỗi model:

| Model | Suy luận TB / p95 mỗi frame | FPS suy luận | FPS cả giải mã | Frame nhận diện được | Không nhận diện được |
|---|---|---|---|---|---|
| lite | 11,3 / 13,2 ms | 88 | 81 | 462/465 | 0,65% |
| full | 15,4 / 16,5 ms | 65 | 61 | 463/465 | 0,43% |
| heavy | 48,5 / 53,6 ms | 21 | 20 | 462/465 | 0,65% |

Chênh lệch một frame không đủ để nói model nào nhận diện tốt hơn, và không có ground truth để so độ chính xác.

Chưa kiểm thử: **webcam thật** (WSL không có `/dev/video*`; chỉ xác nhận báo lỗi đúng và chạy vòng lặp với camera giả), chạy trên Windows, nhiều người trong hình, thiếu sáng, GPU (không khởi tạo được trên máy này).

## Bỏ đăng nhập (ADR 0003) — 2026-12-24

| Phần | Lệnh | Kết quả |
|---|---|---|
| Go, unit và integration trên PostgreSQL thật | `go vet ./...`, `TEST_DATABASE_URL=... go test -race -count=1 ./...` | Đạt, 22 test |
| Contract | `npm run check` | Type của Web khớp OpenAPI |
| Web | `typecheck`, `lint`, `format:check`, `npm test` | Đạt, 17/17 test |
| Web E2E trên Docker | `npm run test:e2e`, camera giả không có người | 2/2 đạt |

- Trên stack Docker: database ở migration 3, không dở dang; `/v1/auth/login` trả 404; request ghi có `Origin` lạ bị trả 403.
- Chưa chạy lại: test Python (code AI không đổi) và E2E với video squat có người.

Các mục bên dưới là kết quả của phiên bản còn đăng nhập.

## Các giai đoạn sau — 2026-12-24

| Phần | Lệnh | Kết quả |
|---|---|---|
| Go | `gofmt -l`, `go vet ./...` | Đạt |
| Go, unit và integration trên PostgreSQL thật | `TEST_DATABASE_URL=... go test -race -count=1 ./...` | Đạt, 27 test trong 5 package |
| Python | `ruff format`, `ruff check`, `mypy` | Đạt |
| Python | `pytest` | 41/41 đạt, với `libGLESv2` lấy từ thư mục tạm; thiếu thư viện này thì các test cần MediaPipe lỗi trên host |
| Contract | `npm run check` | Type của Web khớp OpenAPI |
| Web | `typecheck`, `lint`, `format:check`, `npm test` | Đạt, 20/20 test |
| Web E2E trên Docker | `npm run test:e2e`, camera giả phát video squat 5 rep | 2/2 đạt, đếm đúng 5 rep |
| Web E2E trên Docker | Camera giả không có người | Đạt, trả "không đủ dữ liệu" |

E2E đi hết một vòng: đăng ký, tải lại trang, quay, phân tích, lưu vào buổi tập, thêm hiệp, hoàn thành, xem tiến độ, xóa tài khoản.

### Kiểm tra trên stack Docker

- Gọi thẳng API: đăng ký, đổi token, tải lên hai video. Một video đếm đúng 6 rep, một video quay không đạt bị từ chối.
- Tắt AI: phân tích trả 503 `ai_unavailable`, `/readyz` trả 503; bật lại thì hoạt động.
- 30 lần đăng nhập liên tiếp qua web: từ lần thứ 22 trả 429.
- Database ở migration 2, không dở dang; không còn tài khoản thử hay database `test_*`; không còn video tạm trong container AI.
- Log của API và AI không chứa mật khẩu hay token đã dùng khi thử.

### Đánh giá AI

3 video đếm đúng (sai số tuyệt đối trung bình 0) và 3 video bị từ chối đúng. **Đây không phải độ chính xác của hệ thống**: số video quá ít và chính chúng được dùng để chỉnh ngưỡng. Chi tiết: `research/experiments/2026-12-24-squat-rules-smoke.md`.

### Chưa kiểm thử

- Safari, Firefox.
- Độ chính xác trên người và góc quay chưa thấy; FPS và thời gian xử lý theo từng loại máy.
- Tải đồng thời nhiều người dùng.

## Giai đoạn 1 — 2026-12-24

Chạy trong WSL2 Ubuntu 26.04, i7-11800H, RTX 3050 Ti.

| Phần | Lệnh | Kết quả |
|---|---|---|
| Go | `gofmt -l .`, `go vet ./...`, `go test -race ./...`, `go mod verify` | Đạt |
| Python | `ruff check .`, `ruff format --check .`, `mypy` | Đạt |
| Python | `pytest` | 13 đạt, **1 lỗi** |
| Web | `npm run typecheck`, `lint`, `format:check`, `build` | Đạt |
| Web | `npm test` | 6/6 đạt |
| Web | `E2E_BASE_URL=http://127.0.0.1:15173 npm run test:e2e` | 1/1 đạt, trên stack Docker |
| Docker | `docker compose build`, `docker compose up -d --wait` | 4/4 container healthy |

Test lỗi: `test_pose_landmarker_runs_on_blank_image`, do host thiếu `libGLESv2.so.2`. Khi cung cấp thư viện này từ một thư mục tạm, cả 14 test đều đạt.

### Kiểm tra trên hệ thống đang chạy

- Request ID gửi vào Web xuất hiện trong response và log của Go API. Việc chuyển tiếp sang AI được kiểm tra bằng unit test.
- 404 và 405 trả đúng định dạng lỗi ở cả hai service.
- Dừng AI: `/readyz` trả 503, `/healthz` vẫn 200.
- Go API khởi chạy khi không có database và AI, và dừng với mã thoát 0 khi nhận SIGTERM.
- Token đặt trong query string không xuất hiện trong log.

### Chưa kiểm thử

- Độ chính xác và FPS của AI: chưa có pipeline để đo.
- Cài đặt từ đầu trên một máy Windows sạch.
