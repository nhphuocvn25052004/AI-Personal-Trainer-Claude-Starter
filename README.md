# AI Personal Trainer — Claude Code Starter

Bộ khung dự án nghiên cứu và phát triển hệ thống huấn luyện thể hình thông minh bằng Computer Vision và Machine Learning.

## Stack mục tiêu

- Web: React + TypeScript + Vite
- Mobile: React Native + Expo + TypeScript
- Backend: Go (REST API, nghiệp vụ, xác thực, điều phối)
- AI service: Python (pose estimation, feature extraction, ML inference/training)
- Database: PostgreSQL
- Realtime: WebSocket khi có nhu cầu
- Infra: Docker Compose cho môi trường local

> Trạng thái hiện tại: [docs/progress/IMPLEMENTATION_PROGRESS.md](docs/progress/IMPLEMENTATION_PROGRESS.md). Cách chạy: [docs/setup/INSTALLATION_GUIDE.md](docs/setup/INSTALLATION_GUIDE.md). Claude phải kiểm tra môi trường, đề xuất phiên bản tương thích và xin xác nhận trước khi tạo/cài dependency lớn.

## Bắt đầu

1. Giải nén thư mục này.
2. Mở đúng thư mục gốc `AI-Personal-Trainer-Claude-Starter` trong VS Code.
3. Mở terminal tại thư mục gốc và chạy `claude`.
4. Gửi prompt khởi động ở `docs/claude/BOOTSTRAP_PROMPT.md`.
5. Yêu cầu Claude thực hiện `/project-plan` trước; xem xét kế hoạch rồi mới cho phép code.
6. Sau khi đồng ý, triển khai từng milestone nhỏ, không yêu cầu Claude xây toàn bộ hệ thống trong một lượt.

## Claude Code đã được cấu hình

- `CLAUDE.md`: quy tắc cốt lõi luôn áp dụng.
- `.claude/rules/`: quy tắc theo phạm vi file.
- `.claude/skills/*/SKILL.md`: workflow chuyên biệt, gọi bằng slash command hoặc để Claude tự kích hoạt.
- `docs/`: kiến trúc, quyết định kỹ thuật, nghiên cứu, dataset và kiểm thử.

## Các lệnh Skill chính

| Lệnh | Mục đích |
|---|---|
| `/project-plan` | Khảo sát repo và lập kế hoạch milestone |
| `/architecture-review` | Kiểm tra kiến trúc và dependency |
| `/go-backend` | Phát triển Go API theo phân lớp |
| `/react-web` | Phát triển Web React |
| `/expo-mobile` | Phát triển Mobile Expo |
| `/python-ai` | Phát triển AI/CV/ML service |
| `/dataset-audit` | Kiểm tra dataset, nhãn, license, leakage |
| `/ml-experiment` | Thiết kế và chạy thí nghiệm ML có thể tái lập |
| `/postgres-design` | Thiết kế schema và migration |
| `/test-strategy` | Lập và triển khai chiến lược test |
| `/security-review` | Rà soát bảo mật và dữ liệu riêng tư |
| `/code-review` | Review diff trước khi commit |
| `/release-check` | Kiểm tra điều kiện phát hành |

## Cấu trúc thư mục

```text
AI-Personal-Trainer/
├── apps/
│   ├── web/                         # React + TypeScript + Vite
│   └── mobile/                      # React Native + Expo
├── services/
│   ├── api-go/                      # Go REST API / business layer
│   └── ai-python/                   # Python CV/ML service
├── packages/
│   └── contracts/                   # API schemas, shared contracts
├── data/
│   ├── raw/                         # Dữ liệu gốc, không commit dữ liệu nhạy cảm
│   ├── interim/                     # Dữ liệu trung gian
│   ├── processed/                   # Dữ liệu đã xử lý
│   ├── annotations/                 # Nhãn/annotation
│   └── manifests/                   # Dataset manifests, checksums, splits
├── research/
│   ├── literature/                  # Paper, ghi chú tổng quan
│   ├── datasets/                    # Dataset catalog và license
│   ├── experiments/                 # Cấu hình và kết quả thí nghiệm
│   └── reports/                     # Báo cáo nghiên cứu
├── infra/
│   ├── docker/                      # Dockerfiles và cấu hình container
│   └── scripts/                     # Script vận hành
├── docs/
│   ├── architecture/                # Sơ đồ, ADR, thiết kế hệ thống
│   ├── api/                         # API documentation
│   ├── testing/                     # Test plan, test matrix
│   ├── claude/                      # Hướng dẫn làm việc với Claude
│   └── project/                     # Scope, roadmap, requirements
├── .claude/
│   ├── rules/                       # Quy tắc theo đường dẫn
│   └── skills/                      # Các workflow chuyên biệt
├── .github/workflows/               # CI workflows
├── .env.example
├── .gitignore
├── CLAUDE.md
└── README.md
```

## Nguyên tắc dữ liệu

Không commit video người tham gia, dữ liệu nhận diện cá nhân, model weights lớn, secrets hoặc dataset có điều khoản hạn chế. Chỉ commit metadata, manifest, script, tài liệu và dữ liệu mẫu được phép công khai. Mọi dataset phải có nguồn, license, điều khoản sử dụng và cách trích dẫn rõ ràng.

## Lưu ý quan trọng

Đây là starter kit, không phải sản phẩm hoàn chỉnh. Các thư mục ứng dụng hiện là placeholder. Claude phải tạo từng thành phần sau khi thống nhất kế hoạch, không tự ý dựng toàn bộ codebase.
