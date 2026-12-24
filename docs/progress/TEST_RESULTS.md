# Kết quả kiểm thử

Code mobile đã được gỡ sau các lần chạy này; các dòng về Mobile chỉ còn giá trị lịch sử (commit `a5f4fe7`).

## Giai đoạn 2–6 — 2026-12-24

| Phần | Lệnh | Kết quả |
|---|---|---|
| Go | `gofmt -l`, `go vet ./...` | Đạt |
| Go, unit và integration trên PostgreSQL thật | `TEST_DATABASE_URL=... go test -race -count=1 ./...` | Đạt, 27 test trong 5 package |
| Python | `ruff format`, `ruff check`, `mypy` | Đạt |
| Python | `pytest` | 41/41 đạt, với `libGLESv2` lấy từ thư mục tạm; thiếu thư viện này thì các test cần MediaPipe lỗi trên host |
| Contract | `npm run check` | Type của hai client khớp OpenAPI |
| Web | `typecheck`, `lint`, `format:check`, `npm test` | Đạt, 20/20 test |
| Web E2E trên Docker | `npm run test:e2e`, camera giả phát video squat 5 rep | 2/2 đạt, đếm đúng 5 rep |
| Web E2E trên Docker | Camera giả không có người | Đạt, trả "không đủ dữ liệu" |
| Mobile | `typecheck`, `npm test` | Đạt, 17/17 test |
| Mobile | `expo install --check`, `expo-doctor`, `expo export --platform android` | Đạt (20/20), build bundle được |

E2E đi hết một vòng: đăng ký, tải lại trang, quay, phân tích, lưu vào buổi tập, thêm hiệp, hoàn thành, xem tiến độ, xóa tài khoản.

### Kiểm tra trên stack Docker

- Gọi API theo cách của Mobile: đăng ký, đổi token, tải lên hai video. Một video đếm đúng 6 rep, một video quay không đạt bị từ chối.
- Tắt AI: phân tích trả 503 `ai_unavailable`, `/readyz` trả 503; bật lại thì hoạt động.
- 30 lần đăng nhập liên tiếp qua web: từ lần thứ 22 trả 429.
- Database ở migration 2, không dở dang; không còn tài khoản thử hay database `test_*`; không còn video tạm trong container AI.
- Log của API và AI không chứa mật khẩu hay token đã dùng khi thử.

### Đánh giá AI

3 video đếm đúng (sai số tuyệt đối trung bình 0) và 3 video bị từ chối đúng. **Đây không phải độ chính xác của hệ thống**: số video quá ít và chính chúng được dùng để chỉnh ngưỡng. Chi tiết: `research/experiments/2026-12-24-squat-rules-smoke.md`.

### Chưa kiểm thử

- Mobile trên thiết bị hoặc emulator: quay video thật, upload native, quyền camera thật, chuyển nền. Các phần này trong test đều được thay bằng bản giả.
- iOS, Safari, Firefox.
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
| Mobile | `npm test` | 4/4 đạt |
| Mobile | `npm run typecheck`, `npm run check:deps`, `npx expo-doctor` | Đạt (20/20) |
| Mobile | `npx expo export --platform android` | Build bundle được |
| Docker | `docker compose build`, `docker compose up -d --wait` | 4/4 container healthy |

Test lỗi: `test_pose_landmarker_runs_on_blank_image`, do host thiếu `libGLESv2.so.2`. Khi cung cấp thư viện này từ một thư mục tạm, cả 14 test đều đạt.

### Kiểm tra trên hệ thống đang chạy

- Request ID gửi vào Web xuất hiện trong response và log của Go API. Việc chuyển tiếp sang AI được kiểm tra bằng unit test.
- 404 và 405 trả đúng định dạng lỗi ở cả hai service.
- Dừng AI: `/readyz` trả 503, `/healthz` vẫn 200.
- Go API khởi chạy khi không có database và AI, và dừng với mã thoát 0 khi nhận SIGTERM.
- Token đặt trong query string không xuất hiện trong log.

### Chưa kiểm thử

- Mobile trên thiết bị hoặc emulator.
- iOS.
- Độ chính xác và FPS của AI: chưa có pipeline để đo.
- Cài đặt từ đầu trên một máy Windows sạch.

### Cảnh báo bảo mật còn lại

`npm audit` ở mobile báo 20 lỗ hổng trung bình và 4 cao. Cả 4 lỗi cao nằm ở `parse5`, do môi trường test `jsdom` kéo vào, không nằm trong app. `npm audit fix` không xử lý được; bản sửa ép buộc sẽ hạ Expo xuống SDK 52.
