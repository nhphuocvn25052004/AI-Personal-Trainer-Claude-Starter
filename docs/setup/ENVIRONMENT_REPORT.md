# Báo cáo môi trường

Đo ngày 2026-12-24 trên một máy phát triển. Đây là ảnh chụp lúc cài đặt xong môi trường, không phải yêu cầu tối thiểu; kết quả test mới hơn nằm ở [TEST_RESULTS.md](../progress/TEST_RESULTS.md).

## Máy

| Mục | Giá trị |
|---|---|
| Windows | Windows 11 Pro 26H2, build 26300, 64-bit |
| CPU | Intel Core i7-11800H, 8 nhân / 16 luồng |
| RAM | 16 GB; WSL được cấp 7,6 GB |
| GPU | NVIDIA GeForce RTX 3050 Ti Laptop, 4 GB VRAM; Intel UHD Graphics |
| Driver NVIDIA | 621.24 (Windows), hỗ trợ CUDA tới 13.5 |
| CUDA Toolkit | Không cài, không cần: PyTorch wheel đã kèm CUDA runtime 13.2 |
| Ổ C: | 376 GB, còn trống 22 GB sau khi cài đặt (trước đó 63 GB) |
| Ổ E: | 102 GB, còn trống 63 GB lúc khảo sát |

## Công cụ

| Công cụ | WSL (dùng cho dự án) | Windows |
|---|---|---|
| Hệ điều hành | Ubuntu 26.04.1, WSL 3.0.5, kernel 6.18 | |
| Python | 3.14.4 hệ thống; 3.13.18 trong venv | 3.10.10 |
| Node.js / npm | 22.22.1 / 10.9.11 | 20.19.5 / 11.7.0 |
| Go | 1.27.5 (mới cài, mức user) | không có |
| Git | 2.53.0 | 2.51.2 |
| Docker | Engine 29.1.3, Compose 2.40.3, cài trong Ubuntu | không có Docker Desktop |
| psql | 18.7; cluster PostgreSQL trên host đang tắt, không bị đụng tới | không có |
| FFmpeg | **không có**; image AI có 7.1.6 | không có |
| NVIDIA Container Toolkit | không có, không cần với `compose.gpu.yaml` | |

Phiên bản package: [DEPENDENCY_MATRIX.md](DEPENDENCY_MATRIX.md).

## Kết quả kiểm chứng

| Hạng mục | Kết quả |
|---|---|
| Python: ruff, mypy strict | Đạt |
| Python: pytest trên host | 6 đạt, **1 lỗi**: MediaPipe thiếu `libgles2`. Test này đạt khi cung cấp tạm thư viện đó |
| PyTorch CUDA trên host | Đạt: nhân ma trận khớp CPU, inference MobileNetV3 trên GPU |
| Go: gofmt, vet, test, `go mod verify` | Đạt |
| Web: typecheck, ESLint, Prettier, 4 unit test, build, `npm audit` | Đạt, 0 lỗ hổng |
| Web: Playwright E2E | Đạt với bản build cục bộ và với stack Docker |
| Mobile: typecheck, `expo install --check`, expo-doctor 20/20, bundle Android, Metro khởi động | Đạt |
| Mobile: quyền | Có camera và thư viện ảnh; micro và Face ID đã tắt |
| Docker: build 4 image, 4 container healthy | Đạt |
| Tích hợp: web → API → PostgreSQL và AI | Đạt |
| Khi AI dừng | `/readyz` trả 503 và chỉ ra `ai`; `/healthz` vẫn 200 |
| Dữ liệu PostgreSQL | Còn nguyên sau `restart` và sau `down` rồi `up` |
| AI container: đọc MP4, Pose Landmarker, PyTorch CPU | Đạt |
| Pose Landmarker (lite) trên ảnh mẫu `pose.jpg` của MediaPipe, 1000×667 | Nhận ra 1 người, đủ 33 landmark; trung vị 19,4 ms, p95 20,8 ms mỗi ảnh (100 lần, chế độ IMAGE, trong container CPU, i7-11800H) |
| GPU trong container | Đạt: `torch.cuda.is_available()`, tensor và inference trên RTX 3050 Ti |

## Chưa kiểm chứng và giới hạn

- Mobile chưa chạy trên thiết bị hoặc emulator; `expo start --tunnel` chưa được thử.
- Pose Landmarker mới thử trên một ảnh mẫu. Chưa đo độ chính xác, chưa đo trên video hay nhiều điều kiện camera; con số latency không gồm giải mã video.
- `npm audit` của mobile báo 3 lỗ hổng mức trung bình từ `minimatch` do Expo kéo vào. Cách sửa npm đề xuất là hạ xuống Expo 52 nên không áp dụng.
- 4 GB VRAM giới hạn kích thước mô hình và batch khi huấn luyện.
- `CLAUDE.md` nằm ở `.claude/CLAUDE.md`, không ở thư mục gốc như README mô tả.
