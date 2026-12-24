# Ma trận dependency

Phiên bản chốt ngày 2026-12-24. Nguồn chính xác tuyệt đối là lockfile: `services/ai-python/uv.lock`, `services/api-go/go.sum`, `apps/web/package-lock.json`, `apps/mobile/package-lock.json`.

## Toolchain

| Công cụ | Phiên bản | Phạm vi | Nguồn | Ghi chú tương thích |
|---|---|---|---|---|
| uv | 0.14.0 | Python, dev | github.com/astral-sh/uv | Cài ở `~/.local/bin`; quản lý Python, venv và lockfile |
| Python | 3.13.18 | Python, runtime | uv / image `python` | Python hệ thống (3.14.4) không bị thay đổi |
| Go | 1.27.5 | API, build | go.dev/dl | Cài ở `~/.local/opt/go1.27.5` |
| sqlc | 1.31.1 | API, dev | github.com/sqlc-dev/sqlc | CLI trong `services/api-go/bin`; sinh `internal/store` |
| golang-migrate | 4.20.1 | API, dev | github.com/golang-migrate/migrate | CLI build với driver `postgres`; Compose dùng image cùng phiên bản |
| Node.js | 22.22.1 (host), 22.24.0 (image build) | Web, Mobile | nodejs.org | `react-router` 8 cần Node ≥ 22.22.0 |
| npm | 10.9.11 | Web, Mobile | npmjs.com | |

## Python AI service

| Package | Phiên bản | Loại | Mục đích |
|---|---|---|---|
| torch / torchvision | 2.16.0 / 0.29.2 | runtime | Huấn luyện và inference; extra `cpu` hoặc `cu132` |
| mediapipe | 1.5.0 | runtime | Pose Landmarker |
| opencv-contrib-python | 5.1.0.95 | runtime | Đọc và xử lý video |
| numpy / pandas / scipy | 2.5.5 / 3.1.2 / 1.18.1 | runtime | Tính toán, bảng dữ liệu, tín hiệu |
| scikit-learn / joblib | 1.10.0 / 1.6.0 | runtime | Baseline ML, lưu model |
| fastapi / uvicorn / pydantic | 0.168.4 / 0.58.0 / 2.14.4 | runtime | HTTP API |
| python-multipart / httpx | 0.0.37 / 0.29.0 | runtime | Upload, HTTP client (cũng cần cho TestClient) |
| pytest / pytest-cov | 9.2.0 / 7.1.0 | dev | Test |
| ruff / mypy | 0.17.8 / 2.5.0 | dev | Lint, format, kiểm tra kiểu |
| jsonschema / pyyaml (kèm type stubs) | xem `uv.lock` | dev | Đối chiếu response với OpenAPI |
| matplotlib / jupyter | 3.11.2 / 1.1.1 | dev | Khảo sát dữ liệu (mediapipe cũng kéo matplotlib vào runtime) |

Quyết định:

- **`opencv-contrib-python` thay cho `opencv-python`.** MediaPipe bắt buộc bản contrib, vốn chứa toàn bộ `opencv-python`. Cài cả hai sẽ ghi đè cùng module `cv2`.
- **PyTorch wheel `cu132`** đã chứa CUDA runtime 13.2, nên không cần CUDA Toolkit trên máy. Driver phải hỗ trợ CUDA 13.x; driver hiện tại báo 13.5.
- `cpu` và `cu132` được khai báo xung đột trong `pyproject.toml`, nên không thể cài lẫn.

## Go API

| Package | Phiên bản | Loại | Mục đích |
|---|---|---|---|
| go-chi/chi/v5 | 5.5.0 | runtime | Router |
| jackc/pgx/v5 | 5.13.0 | runtime | PostgreSQL driver và pool |
| go-playground/validator/v10 | 10.30.6 | runtime | Kiểm tra cấu hình và request |
| stretchr/testify | 1.12.1 | test | Assertion |
| getkin/kin-openapi | 0.154.0 | test | Đối chiếu response với OpenAPI |
| golang-jwt/jwt/v5 | 5.4.0 | runtime | Access token |
| golang.org/x/crypto | xem `go.sum` | runtime | Băm mật khẩu Argon2id |

TypeScript type được sinh bằng `openapi-typescript` 7.13.0, đặt riêng trong `packages/contracts` cùng TypeScript 5.9.3 vì công cụ này chưa hỗ trợ TypeScript 6 của hai app.

## Web

| Package | Phiên bản | Loại | Mục đích |
|---|---|---|---|
| react / react-dom | 19.3.1 | runtime | UI |
| react-router | 8.5.5 | runtime | Routing |
| @tanstack/react-query | 5.108.9 | runtime | Server state |
| zod | 4.6.7 | runtime | Kiểm tra dữ liệu |
| openapi-fetch | 0.17.0 | runtime | Gọi API theo type sinh từ contract |
| zustand, react-hook-form, @hookform/resolvers | 5.1.1, 7.94.0, 7.0.26 | runtime | Trạng thái đăng nhập, form |
| lucide-react | 1.96.0 | runtime | Đã cài theo yêu cầu, chưa dùng trong code |
| vite / @vitejs/plugin-react | 8.4.5 / 6.4.0 | dev | Build |
| typescript | 6.0.3 | dev | `typescript-eslint` 8.77 yêu cầu `<6.1.0`, nên chưa dùng 7.x |
| vitest / jsdom | 5.1.2 / 29.1.1 | dev | Unit test; jsdom ≥ 30 cần Node ≥ 22.22.2 |
| Testing Library (react, dom, jest-dom, user-event) | 16.3.3, 10.4.2, 8.0.0, 14.6.15 | dev | Component test |
| @playwright/test | 1.66.1 | dev | E2E trên Chromium |
| eslint / typescript-eslint / prettier | 10.17.0 / 8.77.0 / 3.10.3 | dev | Lint, format |

## Mobile

| Package | Phiên bản | Loại | Mục đích |
|---|---|---|---|
| expo / react-native | 58.1.5 / 0.88.2 | runtime | Expo SDK 58 |
| react / react-dom | 19.3.0 | runtime | Expo ghim bản này; `react-dom` phải trùng `react` để npm giải được peer dependency |
| expo-router | 58.1.x | runtime | Navigation (kèm screens, safe-area-context, linking, constants) |
| expo-camera, expo-image-picker, expo-file-system, expo-secure-store | 58.0.x | runtime | Camera, chọn video, file, lưu token |
| @tanstack/react-query, zod | 5.108.9, 4.6.7 | runtime | Server state, kiểm tra dữ liệu |
| zustand | 5.1.1 | runtime | Trạng thái đăng nhập |
| openapi-fetch | 0.17.0 | runtime | Gọi API theo type sinh từ contract, giống Web |
| expo-keep-awake | xem lockfile | runtime | Giữ màn hình sáng khi quay, nếu không video bị ngắt giữa chừng |
| jest-expo / jest / @testing-library/react-native | 58.0.18 / 30.5.2 / 14.1.1 | dev | Unit và component test |
| typescript | 6.0.3 | dev | Phiên bản theo template SDK 58 |

React của Web (19.3.1) và Mobile (19.3.0) khác nhau có chủ đích: hai app có lockfile riêng và Expo quyết định phiên bản phía mobile.

## Base image

| Image | Dùng cho |
|---|---|
| `python:3.13.18-slim-trixie`, `ghcr.io/astral-sh/uv:0.14.0` | AI |
| `golang:1.27.5-alpine3.25`, `alpine:3.23` | API |
| `node:22.24.0-alpine3.24`, `nginxinc/nginx-unprivileged:1.30.6-alpine3.24` | Web |
| `postgres:18.7-alpine3.24` | Database |

Redis và MinIO không được thêm: kiến trúc có nhắc object storage nhưng chưa có luồng nào dùng tới.
