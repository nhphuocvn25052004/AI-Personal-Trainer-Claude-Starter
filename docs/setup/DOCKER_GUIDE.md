# Hướng dẫn Docker

## Thành phần

| Service | Build context | Image | Port host → container | Network |
|---|---|---|---|---|
| `web` | `apps/web` | `ai-personal-trainer/web:dev` | 15173 → 8080 | frontend |
| `api` | `services/api-go` | `ai-personal-trainer/api:dev` | 18080 → 8080 | frontend, backend |
| `ai` | `services/ai-python` | `ai-personal-trainer/ai:cpu` hoặc `:cu132` | 18090 → 8000 | backend |
| `postgres` | (image chính thức) | `postgres:18.7-alpine3.24` | 15432 → 5432 | backend |

- `migrate` chạy một lần mỗi khi `up`, áp dụng migration trong `services/api-go/db/migrations` rồi thoát; `api` chỉ khởi động khi bước này thành công.
- Port host chỉ mở trên `127.0.0.1` và đổi được trong `.env`. Ứng dụng không có đăng nhập nên không được mở port ra mạng ngoài.
- Các service gọi nhau bằng tên: `postgres:5432`, `http://ai:8000`, `http://api:8080`. `web` không nằm cùng mạng với database và AI.
- Nginx trong `web` chuyển `/api/*` tới Go API và bỏ tiền tố `/api`, nên trình duyệt không cần CORS. Nginx cũng chặn body trên 55 MB và đặt Content-Security-Policy.
- Dữ liệu PostgreSQL nằm trong named volume `ai-personal-trainer_postgres_data`.
- Model weights không nằm trong image; `services/ai-python/data/models` được mount chỉ đọc vào `/srv/data/models` của `ai` và vào thư mục `/models/` mà `web` phục vụ cho trình duyệt.
- Ba image tự build đều chạy bằng user không phải root.

## Vận hành

Tạo `.env` trước theo [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md).

```bash
docker compose build                 # build; một service: docker compose build api
docker compose up -d --wait          # chạy và chờ tới khi healthy
docker compose ps
docker compose logs -f               # một service: docker compose logs -f api
docker compose restart
docker compose up -d --build api     # build lại và thay một service
docker compose down                  # dừng an toàn, giữ dữ liệu
```

## Health và readiness

| Endpoint | Ý nghĩa |
|---|---|
| `GET :18080/healthz` | Tiến trình API còn sống; đây là healthcheck của container |
| `GET :18080/readyz` | API gọi được PostgreSQL và AI; trả 503 kèm tên phụ thuộc bị lỗi |
| `GET :18090/healthz` | AI service sống, kèm `device` là `cpu` hoặc `cuda` |

`docker compose ps` báo `api` healthy chưa chắc database và AI đều thông. Kiểm tra `/readyz` để biết điều đó.

## GPU

```bash
docker compose -f compose.yaml -f compose.gpu.yaml up -d --build --wait ai
curl http://127.0.0.1:18090/healthz        # phải có "device":"cuda"
docker compose exec ai /usr/lib/wsl/lib/nvidia-smi
```

Quay lại CPU: `docker compose up -d --wait ai`.

`compose.gpu.yaml` dùng cơ chế GPU của WSL2: mount `/dev/dxg` và `/usr/lib/wsl` (driver do Windows cung cấp) vào container, nên không cần NVIDIA Container Toolkit. File này **không** chạy được trên máy Linux thật; ở đó cần cài Toolkit và khai báo `gpus: all`.

Image GPU lớn khoảng 10,7 GB. Kiểm tra dung lượng trống của ổ **Windows** chứa đĩa ảo WSL trước khi build, vì `df /` trong WSL hiển thị dung lượng tối đa chứ không phải phần còn trống thật.

## Lệnh có thể xóa dữ liệu

Không chạy khi chưa sao lưu và chắc chắn về phạm vi. Docker Engine trên máy này đang chứa container và volume của nhiều dự án khác.

| Lệnh | Hậu quả |
|---|---|
| `docker compose down -v` | Xóa toàn bộ database của dự án |
| `docker volume rm`, `docker volume prune` | Xóa volume, kể cả của dự án khác |
| `docker system prune --volumes` | Xóa tài nguyên không dùng của **mọi** dự án |

Sao lưu trước khi thao tác:

```bash
docker compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > backup.sql
```
