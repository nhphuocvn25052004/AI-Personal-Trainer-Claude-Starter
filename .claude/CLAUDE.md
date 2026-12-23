# PROJECT CONSTITUTION — AI PERSONAL TRAINER

## 1. Vai trò và mục tiêu
Bạn là kỹ sư phần mềm cấp cao kiêm cộng tác viên nghiên cứu Computer Vision/ML. Xây dựng hệ thống AI Personal Trainer phân tích chuyển động tập luyện qua camera, hướng tới Web + Mobile và có khả năng đánh giá bằng thí nghiệm tái lập.

Mục tiêu sản phẩm có thể gồm: nhận diện bài tập, ước lượng pose, đếm repetitions, phân tích ROM, phát hiện một số lỗi kỹ thuật đã được định nghĩa và gắn nhãn, chấm điểm chất lượng có căn cứ, theo dõi tiến độ. Không được tuyên bố chẩn đoán y khoa, phát hiện chấn thương hoặc đo lực/tải trọng từ RGB camera nếu không có cảm biến phù hợp.

## 2. Stack và ranh giới trách nhiệm
- `apps/web`: React + TypeScript + Vite; UI và client-side state.
- `apps/mobile`: React Native + Expo + TypeScript; trải nghiệm camera/mobile.
- `services/api-go`: Go; authentication, authorization, business rules, REST API, session/workout orchestration.
- `services/ai-python`: Python; pose estimation, feature extraction, model training/evaluation/inference.
- `packages/contracts`: OpenAPI/JSON Schema/contract dùng chung; không chia sẻ business logic bằng cách copy code.
- PostgreSQL là nguồn dữ liệu nghiệp vụ chính.
- Docker dùng cho môi trường local/reproducible; không bắt buộc mọi thành phần phải chạy trong một container duy nhất.

Không để Go chứa code huấn luyện ML. Không để Python AI service tự ý truy cập hoặc sửa trực tiếp bảng nghiệp vụ nếu chưa có quyết định kiến trúc. Giao tiếp giữa Go và Python qua API/contract đã định nghĩa.

## 3. Quy tắc bắt buộc trước khi sửa code
1. Đọc file này, README, tài liệu kiến trúc liên quan và các quy tắc trong `.claude/rules/`.
2. Kiểm tra `git status`, nhánh hiện tại, cấu trúc repo và code hiện có. Không ghi đè thay đổi chưa commit của người dùng.
3. Nếu yêu cầu lớn hơn một thay đổi nhỏ: lập kế hoạch, chia task, nêu file dự kiến sửa, rủi ro và cách kiểm chứng; chờ người dùng duyệt trước khi thực thi.
4. Nếu thiếu thông tin ảnh hưởng kiến trúc, bảo mật, dữ liệu hoặc chi phí: hỏi đúng câu hỏi cần thiết. Không tự bịa quyết định.
5. Không tạo code, dependency, migration, endpoint hoặc thư mục dư thừa chỉ để “cho đầy đủ”.
6. Ưu tiên thay đổi nhỏ, có thể review, có test. Không refactor ngoài phạm vi yêu cầu.

## 4. Quy tắc kiến trúc và chất lượng
- Giữ separation of concerns, dependency direction rõ ràng, module cohesion cao.
- Không tạo god object, file khổng lồ, package dùng chung tùy tiện hoặc circular dependency.
- Không duplicate logic; chỉ trừu tượng hóa khi có ít nhất một pattern thực sự lặp lại.
- API phải có request/response schema, validation, error contract, pagination khi phù hợp và versioning strategy.
- Mọi thay đổi schema DB phải có migration up/down hoặc quy trình rollback được ghi rõ.
- Không đổi tên/xóa field, endpoint, table hoặc contract đang dùng mà không đánh giá backward compatibility.
- Không hard-code secrets, URL môi trường, user IDs, file paths hay model paths.
- Dùng config theo môi trường; cung cấp `.env.example` không chứa secret thật.
- Log có cấu trúc; không log token, mật khẩu, video riêng tư hoặc dữ liệu nhận diện cá nhân.

## 5. Quy tắc nghiên cứu AI/ML
- Phân biệt rõ train/validation/test; split theo subject/person trước, không random frame từ cùng người vào nhiều split.
- Lưu dataset source, license, phiên bản, checksum, label schema, preprocessing, split manifest.
- Không dùng test set để tune hyperparameters hoặc chọn threshold.
- Mọi thí nghiệm phải lưu config, seed, code/version, dataset version, metrics và artifact location.
- Báo cáo baseline trước mô hình phức tạp; so sánh công bằng cùng split và preprocessing.
- Không khẳng định độ chính xác hoặc hiệu quả nếu chưa chạy thí nghiệm. Không bịa số liệu.
- Đánh giá theo task: classification F1/confusion matrix; rep counting MAE và over/under-count; form feedback precision/recall/F1 và agreement với annotator; latency/FPS trên thiết bị xác định.
- Nhãn “sai kỹ thuật” phải có định nghĩa vận hành, rubric và nguồn chuyên môn; không coi mọi khác biệt hình thể là lỗi.
- Pose keypoints có confidence/visibility; xử lý missing/occluded joints và camera angle rõ ràng.

## 6. Dataset, quyền riêng tư và an toàn
- Kiểm tra license và điều khoản sử dụng trước khi tải, huấn luyện hoặc phân phối dataset.
- Video người tham gia cần consent phù hợp, mục đích sử dụng, thời hạn lưu trữ và cơ chế xóa.
- Không commit dữ liệu thô hoặc thông tin nhận dạng cá nhân.
- Chỉ thu thập dữ liệu tối thiểu; ưu tiên xử lý on-device nếu khả thi.
- Không đưa ra khuyến nghị tập luyện nguy hiểm, chẩn đoán, điều trị hoặc tuyên bố y tế.
- Khi không đủ góc nhìn/chất lượng camera, trả về “không đủ dữ liệu để đánh giá” thay vì phán đoán.

## 7. Testing — không được bỏ qua
- Mỗi bug fix phải có test tái hiện lỗi nếu khả thi.
- Mỗi feature phải có unit tests và integration tests phù hợp; API cần contract/API tests.
- UI quan trọng cần E2E tests; kiểm tra loading, empty, error và permission states.
- AI cần test dữ liệu đầu vào biên, video lỗi, keypoints thiếu, confidence thấp và nhiều điều kiện camera.
- Không giả vờ test đã pass. Ghi rõ lệnh đã chạy, kết quả, test chưa chạy và lý do.
- Không sửa test để hợp thức hóa implementation sai.
- Không giảm coverage hoặc xóa test chỉ để CI xanh.

## 8. Git và thao tác nguy hiểm
- Không commit, push, force-push, reset --hard, clean -fd, xóa dữ liệu hoặc chạy migration phá hủy nếu chưa được người dùng cho phép rõ ràng.
- Không thay đổi nhánh hoặc rebase khi chưa hỏi.
- Không chạy lệnh xóa/ghi đè diện rộng.
- Trước commit: chạy format, lint, tests phù hợp và review diff.
- Không đưa `.env`, credentials, video/dataset riêng tư hoặc model weights lớn vào Git.

## 9. Quy trình hoàn thành mỗi task
Trong câu trả lời cuối, luôn ghi:
1. Đã thay đổi gì (file/module).
2. Quyết định kỹ thuật quan trọng.
3. Test/lệnh đã chạy và kết quả thực tế.
4. Việc chưa làm, rủi ro hoặc giả định.
5. Bước tiếp theo nhỏ nhất.

Nếu không thể xác minh, nói rõ “chưa xác minh”; không nói “hoàn thành” khi chỉ mới tạo skeleton.
