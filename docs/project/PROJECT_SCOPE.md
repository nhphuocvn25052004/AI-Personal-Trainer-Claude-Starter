# Project Scope — AI Personal Trainer

## Mục tiêu
Nghiên cứu và xây dựng nền tảng hỗ trợ phân tích bài tập thể hình qua camera bằng Computer Vision và Machine Learning.

## Nhóm chức năng dự kiến
- Hồ sơ và cấu hình của một người dùng, không đăng nhập.
- Danh mục bài tập và hướng dẫn.
- Camera capture / video upload có consent.
- Pose estimation và keypoint processing.
- Exercise recognition.
- Repetition counting.
- Range of Motion (ROM) analysis.
- Form feedback cho lỗi đã được định nghĩa và gán nhãn.
- Workout session, lịch sử và tiến độ.
- Dashboard và AI Coach (giai đoạn sau).

## Phạm vi nghiên cứu ban đầu
Bắt đầu với một số bài tập có thể quan sát rõ bằng camera. Squat có thể là bài tập nghiên cứu trọng tâm; Push-up và Bicep Curl có thể dùng để kiểm tra khả năng tổng quát hóa. Danh sách cuối cùng phải dựa trên dataset, góc camera, nhãn và khả năng thu thập dữ liệu.

## Ngoài phạm vi
- Chẩn đoán bệnh/chấn thương.
- Đo lực, tải trọng hoặc hoạt động cơ bắp chỉ từ video RGB.
- Tự động đưa ra chỉ định y khoa.
- Cam kết độ chính xác trước khi đánh giá trên test set độc lập.

## Người dùng mục tiêu
Người tập thể hình phổ thông, huấn luyện viên và nhóm nghiên cứu; persona và quyền truy cập sẽ được xác định trong giai đoạn requirements.
