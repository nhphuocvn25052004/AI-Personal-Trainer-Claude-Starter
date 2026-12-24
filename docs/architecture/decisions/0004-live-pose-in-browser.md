# ADR 0004: Khung xương trực tiếp chạy trong trình duyệt

- Status: Accepted (2026-12-24, chủ dự án duyệt)
- Context: Mở camera chỉ hiện hình, người dùng không biết mình đã đứng đúng chỗ chưa cho tới khi gửi video. ADR 0002 không có phản hồi trực tiếp.
- Decision: Web chạy MediaPipe Pose Landmarker (lite, CPU) bằng `@mediapipe/tasks-vision` và vẽ khung xương phủ lên hình camera, tối đa 15 lần mỗi giây. Đếm rep và nhận xét vẫn do Python làm trên video đã gửi; ADR 0002 giữ nguyên.
- Rationale: Hình camera không rời khỏi máy và không có độ trễ mạng. Gửi từng frame tới Python cần thêm giao thức streaming và chiếm AI service, vốn chỉ xử lý một video mỗi lần.
- Riêng tư: Thư viện gửi số liệu hiệu năng và sử dụng về Google (`odml.pa.googleapis.com`) và không có tùy chọn tắt trong API công khai đã xem. CSP `connect-src 'self'` chặn việc này, cả trong nginx lẫn Vite; `e2e/pose.spec.ts` kiểm tra. **Triển khai bằng máy chủ web khác phải giữ CSP này.**
- Consequences:
  - CSP phải cho phép `'wasm-unsafe-eval'`.
  - Lần mở camera đầu tiên tải khoảng 14 MB WASM và 5,8 MB model từ máy chủ web. Thiếu model thì chỉ mất khung xương.
  - Ngưỡng độ tin cậy 0,5 và danh sách khớp trong `apps/web/src/components/pose.ts` phải khớp với `squat.py`.
  - Nhận diện chạy trên luồng chính của trang. Nếu máy yếu bị giật thì chuyển sang Web Worker.
