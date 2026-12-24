# API contracts

| File | Bên cung cấp | Bên gọi |
|---|---|---|
| `openapi/api.yaml` | Go API | Web, Mobile |
| `openapi/ai-service.yaml` | Python AI service | Go API |

Sửa contract trước, sau đó mới sửa code. Test của từng service đối chiếu response thật với các file này:

- Go: `services/api-go/internal/server/contract_test.go` (cả hai tài liệu hợp lệ) và `internal/api/api_test.go` (mọi request và response nghiệp vụ, mọi route có trong contract)
- Python: `services/ai-python/tests/test_contract.py`

`npm run generate` sinh type cho Web và Mobile (`src/api/schema.d.ts`); không sửa tay các file đó. `npm run check` báo lỗi nếu chúng lệch contract.

Mọi lỗi dùng chung `ErrorResponse`. Đổi hoặc xóa field đang dùng cần đánh giá tương thích ngược.
