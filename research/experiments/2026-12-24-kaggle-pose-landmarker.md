# Pose Landmarker trên dataset Kaggle Workout/Exercises Video — 2026-12-24

Kiểm thử pose estimation, không huấn luyện, không chỉnh ngưỡng. Dataset không có ground truth về khớp nên **không đo được độ chính xác**.

## Dataset

- Nguồn: https://www.kaggle.com/datasets/hasyimabdillah/workoutfitness-video, phiên bản 5, tác giả Hasyim Abdillah, truy cập 2026-12-24.
- License: CC BY-NC-SA 4.0 (ghi công, phi thương mại, chia sẻ tương tự). Tác giả ghi phần lớn video lấy từ YouTube, nên license này **có thể không bao trùm quyền của người quay gốc**. Chỉ dùng nội bộ, không đăng lại video hay hình cắt từ video.
- File zip SHA-256: `3a68a8dca34e416657974de6ae64a6ccc65a3f4589931643a407e9ff1ffcb708`.
- 652 video trong 22 nhóm, 4,9 GB sau giải nén; tên và kích thước khớp danh sách của Kaggle. 590 mp4, 62 mov, đều H.264.
- Mọi video giải mã được hết. Không có file trùng hệt; không kiểm tra các đoạn cắt từ cùng một video gốc.
- Thời lượng trung vị 5 giây (1–228 giây); 24–60 FPS; chủ yếu 1280×720 và 1920×1080.
- Số video: barbell biceps curl 62, bench press 61, push-up 56, lat pulldown 51, tricep Pushdown 50, lateral raise 37, incline bench press 33, deadlift 32, squat 29, chest fly machine 28, pull Up 26, leg extension 25, leg raises 21, t bar row 21, tricep dips 20, hammer curl 19, hip thrust 18, shoulder press 17, romanian deadlift 14, russian twist 13, decline bench press 12, plank 7.
- MediaPipe lite trên 8 frame mỗi video: thấy người rõ 581, một phần 67, không thấy 4. Cả 4 video này thật ra có người, bị tạ che hoặc bị cắt khung.
- Nhãn chỉ là tên thư mục bài tập, không nói kỹ thuật đúng hay sai. Không có mã người tập, nên chưa chia train/test theo người được.

## Cấu hình

Chế độ VIDEO, một người, ba ngưỡng tin cậy 0,5, CPU, mọi frame ở độ phân giải gốc. MediaPipe 1.5.0, i7-11800H, WSL2. Chạy lần lượt, một lần mỗi cặp video–model.

Mẫu chính: 8 video mỗi nhóm squat, push-up, barbell biceps curl, lấy đều theo tên file, không lọc theo kết quả. Ca khó: 8 video chọn tay, tính riêng. Lệnh nằm trong [README](../../services/ai-python/README.md#kiểm-thử-trên-dataset-kaggle).

## Kết quả

96/96 lượt chạy (32 video × 3 model) thành công.

| Mẫu chính, 24 video, 4.093 frame | Lite | Full | Heavy |
|---|---|---|---|
| Frame có người / không | 4.070 / 23 | 4.083 / 10 | 4.083 / 10 |
| Tỉ lệ nhận diện | 99,44% | 99,76% | 99,76% |
| — squat | 99,86% | 99,95% | 99,95% |
| — push-up | 99,10% | 100% | 100% |
| — barbell biceps curl | 98,80% | 98,92% | 98,92% |
| Landmark tin cậy (≥ 0,5) | 81,3% | 79,5% | 74,4% |
| Suy luận trung bình mỗi frame | 11,6 ms | 15,6 ms | 46,5 ms |
| FPS suy luận | 86 | 64 | 21,5 |
| FPS gồm giải mã | 74 | 57 | 21 |
| Tổng thời gian xử lý | 55 s | 72 s | 198 s |
| Khác vị trí so với heavy, % chiều dài thân | 4,1 | 2,6 | |

| Ca khó, 8 video, 965 frame | Lite | Full | Heavy |
|---|---|---|---|
| Tỉ lệ nhận diện | 65,9% | 59,2% | 65,2% |

- Landmark tin cậy là độ tự tin của chính model. Heavy tự tin thấp hơn, không có nghĩa là kém hơn.
- FPS của ca khó không dùng để so sánh: frame không thấy người bỏ qua bước tìm khớp nên chạy nhanh hơn.

## Quan sát bằng mắt

Xem 2 frame (30% và 65% thời lượng) của mỗi video squat, push-up và ca khó, cho cả ba model. Đây là nhận xét định tính, không phải phép đo; 8 video biceps curl chưa được xem theo cách này.

| Trường hợp | Video | Kết quả |
|---|---|---|
| Đứng thẳng | squat_18, romanian deadlift_6 | Tốt ở cả ba model |
| Cúi xuống | romanian deadlift_6 | Bám được thân và chân; chân bị tạ che lệch nhẹ |
| Squat | 8 video | Tốt khi thấy trọn người (squat_18, squat_8, squat_14). **squat_24 sai**: khi đầu ra khỏi khung, lite và full gắn thân hoặc tay vào chân; heavy đúng ở cả hai frame |
| Push-up | 8 video | Tốt khi quay ngang thấy trọn người. push-up_25 (cận cảnh) sai phần thân và chân ở cả ba |
| Chuyển động nhanh | push-up_31 (khoảng một lần mỗi giây) | Full và heavy bám được; lite mất 7% frame và đặt sai khuỷu tay ở điểm thấp nhất |
| Ánh sáng yếu | russian twist_2 (độ sáng trung bình 10/255) | Tốt: người được chiếu sáng trên nền tối. Trường hợp cả người bị tối chỉ có dbp_12, bị chữ che thêm, và cả ba đều sai |
| Che khuất, cắt khung | bench press_50, lat pulldown_6, leg extension_14, barbell biceps curl_41 | Kém: không thấy người, hoặc báo có người nhưng khung xương nằm trên tạ hay tường |
| Góc quay | nghiêng, chính diện, sau lưng (squat_8), chéo, từ đầu người (push-up_12) | Bám được khi thấy trọn người. Khớp phía khuất kém tin cậy khi quay nghiêng |
| Nhiều người | squat_4, deadlift_12 (màn hình chia đôi) | Chỉ theo một người. deadlift_12: lite và full gắn một chân vào đĩa tạ |

**Tỉ lệ nhận diện cao không có nghĩa là khớp đúng.** squat_24 đạt 98–99% và deadlift_12 đạt 100%, dù có frame khung xương sai rõ rệt.

## Đề xuất

**Giữ Lite làm mặc định** cho web và API. Chênh lệch tỉ lệ nhận diện với Full chỉ 0,3 điểm phần trăm, Lite nhanh nhất, và chưa có bằng chứng rằng Full đúng hơn.

**Heavy là ứng viên cho phân tích video đã quay**: trong các frame đã xem, chỉ Heavy đúng ở squat_24 và deadlift_12. Bằng chứng này còn mỏng. Trước khi đổi, cần gắn nhãn khớp cho một số frame rồi đo sai số.

Dù dùng model nào, cần yêu cầu thấy trọn người và không dùng riêng việc "có phát hiện người" để kết luận pose đáng tin.
