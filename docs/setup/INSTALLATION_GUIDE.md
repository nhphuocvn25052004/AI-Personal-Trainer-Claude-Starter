# Hướng dẫn cài đặt

Môi trường phát triển chạy trong **WSL2 (Ubuntu)** trên Windows 11, không chạy trực tiếp trên Windows. Mọi lệnh dưới đây chạy trong terminal WSL tại thư mục gốc của repo.

## 0. Chuẩn bị Windows (chỉ làm một lần)

Bỏ qua nếu đã có WSL2 và Docker. Các bước này chưa được chạy thử trên một máy sạch.

1. Mở PowerShell bằng quyền Administrator, chạy `wsl --install -d Ubuntu`, rồi khởi động lại máy.
2. Nếu có GPU NVIDIA, cài driver NVIDIA **trên Windows**. Không cài driver NVIDIA bên trong Ubuntu.
3. Cài Docker theo một trong hai cách: Docker Desktop với WSL integration, hoặc Docker Engine ngay trong Ubuntu. Dự án đang được kiểm chứng với cách thứ hai.
4. Mở Ubuntu và clone repo vào thư mục home của Linux, ví dụ `~/AI-Personal-Trainer`. Không đặt repo trong `/mnt/c` vì đọc ghi rất chậm.
5. Trong VS Code trên Windows, cài extension WSL rồi chạy `code .` từ thư mục repo trong Ubuntu.

Trình duyệt trên Windows mở được các địa chỉ `http://localhost:...` của dịch vụ chạy trong WSL.

## 1. Yêu cầu hệ thống

Cần quyền sudo, chạy một lần:

```bash
sudo apt update && sudo apt install -y libgles2 ffmpeg curl git gcc
```

- `libgles2`: MediaPipe không khởi tạo được Pose Landmarker nếu thiếu (`libGLESv2.so.2: cannot open shared object file`).
- `gcc`: cần để build `sqlc`.
- Docker Engine và Compose V2 phải hoạt động: `docker version && docker compose version`.
- Node.js ≥ 22.22.0 và npm.

Cài `uv` 0.14.0 (<https://docs.astral.sh/uv/>) và Go 1.27.5 (<https://go.dev/dl/>), kiểm tra checksum rồi đưa vào `PATH`. Trên máy hiện tại chúng nằm trong `~/.local/bin`.

## 2. Cấu hình

```bash
cp .env.example .env
```

Thay `change-me` (cả hai chỗ phải giống nhau). Tạo giá trị ngẫu nhiên bằng `openssl rand -hex 24`. Không commit `.env`.

## 3. Chạy toàn bộ bằng Docker

```bash
python3 services/ai-python/scripts/download_pose_model.py   # model MediaPipe, kiểm tra checksum
docker compose up -d --build --wait                         # tự chạy migration trước khi bật API
```

Mở <http://localhost:15173>. Chi tiết và GPU: [DOCKER_GUIDE.md](DOCKER_GUIDE.md).

## 4. Chạy từng service trên host

### Python AI

```bash
cd services/ai-python
uv sync --extra cu132        # máy không có GPU NVIDIA: --extra cpu
source .venv/bin/activate
ruff check . && ruff format --check . && mypy && pytest
uvicorn app.main:app --reload --port 18090
```

`uv` tự tải Python 3.13 riêng cho dự án. Notebook: `jupyter lab`. Demo webcam, video và module pose: [README](../../services/ai-python/README.md).

### Go API

```bash
infra/scripts/install-go-tools.sh   # sqlc, migrate -> services/api-go/bin
docker compose up -d --wait postgres ai
set -a; . ./.env; set +a
cd services/api-go
go vet ./...
TEST_DATABASE_URL="$DATABASE_URL" go test -race -count=1 ./...
go run ./cmd/api
```

Thiếu `TEST_DATABASE_URL` thì các integration test bị **bỏ qua**, không phải đạt. Mỗi test tự tạo rồi xóa một database `test_*` riêng, không đụng tới dữ liệu phát triển.

Sau khi sửa `db/queries`, chạy `bin/sqlc generate`. Áp dụng migration mới: `docker compose up -d migrate` (hoặc `bin/migrate -path db/migrations -database "$DATABASE_URL" up`).

### Contract và TypeScript type

```bash
cd packages/contracts && npm ci
npm run generate     # sinh lại type cho Web sau khi sửa OpenAPI
npm run check        # báo lỗi nếu type đã sinh lệch contract
```

### Web

```bash
cd apps/web
npm ci
npm run typecheck && npm run lint && npm test && npm run build
npx playwright install chromium && npm run test:e2e
npm run dev                  # http://localhost:15174, /api chuyển tới localhost:18080
```

Chạy E2E với stack Docker thật: `E2E_BASE_URL=http://127.0.0.1:15173 E2E_ALLOW_DATA_RESET=1 npm run test:e2e`. **Test này xóa toàn bộ dữ liệu của ứng dụng khi kết thúc**; không đặt `E2E_ALLOW_DATA_RESET` thì luồng tập luyện bị bỏ qua. Mặc định camera giả không có người, nên kết quả đúng là "không đủ dữ liệu". Để kiểm tra đếm rep, đặt thêm `E2E_CAMERA_FILE` (file `.mjpeg`, 30 khung hình/giây, squat quay nghiêng) và `E2E_CAMERA_REPS` (số rep đúng).

## 5. Port trên host

Chỉ mở trên `127.0.0.1`. Các port mặc định quen thuộc (5432, 8000, 8080, 5173, 3000) đang được dự án khác trên máy sử dụng.

| Port | Dịch vụ | Biến trong `.env` |
|---|---|---|
| 15173 | Web (Docker) | `WEB_HOST_PORT` |
| 15174 | Web (`npm run dev`) | `WEB_DEV_PORT` (đặt trong shell hoặc `apps/web/.env`) |
| 18080 | Go API | `API_HOST_PORT` / `API_PORT` |
| 18090 | AI service | `AI_HOST_PORT` |
| 15432 | PostgreSQL | `POSTGRES_HOST_PORT` |

## 6. Xử lý sự cố

| Triệu chứng | Cách xử lý |
|---|---|
| `libGLESv2.so.2: cannot open shared object file` | `sudo apt install -y libgles2` |
| `address already in use` | Đổi port tương ứng trong `.env`, hoặc dừng container cùng service |
| API trả 503 ở `/readyz` | Xem `checks` để biết `database` hay `ai` lỗi, rồi `docker compose logs api` |
| `password authentication failed` sau khi đổi `.env` | Mật khẩu chỉ được đặt khi volume tạo lần đầu; đổi trong DB bằng `ALTER USER` |
| `npm` báo `EBADENGINE` | Dùng Node ≥ 22.22.0 |
| `torch.cuda.is_available()` là `False` trên host | Kiểm tra `nvidia-smi` trong WSL và chắc chắn đã sync với `--extra cu132` |
