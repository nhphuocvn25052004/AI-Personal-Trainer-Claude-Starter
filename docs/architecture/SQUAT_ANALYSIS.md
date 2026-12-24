# Phân tích Squat — phương pháp và giới hạn

Phiên bản: `squat-rules-0.1.0`. Đây là **baseline theo luật hình học**, không phải mô hình đã huấn luyện. Phần học máy duy nhất là MediaPipe Pose Landmarker (lite) để tìm khớp.

## Pipeline

| Bước | Module | Cách làm |
|---|---|---|
| Đọc video | `video.py` | Lấy mẫu tối đa 15 frame/giây theo timestamp; tối đa 60 giây; thu nhỏ cạnh dài về 640 px |
| Tìm người và khớp | `pose.py` | 33 điểm, một người, chế độ VIDEO |
| Chuẩn hóa | `pose.py`, `squat.py` | Sửa tỉ lệ khung hình; khoảng cách chia cho chiều dài thân |
| Kiểm tra điều kiện | `squat.py` | Từ chối nếu không có người, khớp bị che, hoặc không quay nghiêng |
| Góc khớp | `geometry.py` | Gối (hông–gối–cổ chân), hông (vai–hông–gối), độ nghiêng thân so với phương đứng |
| Đếm rep | `squat.py` | Máy trạng thái có trễ trên góc gối |
| Nhận diện chuyển động | `squat.py` | Mỗi rep phải thỏa điều kiện ROM gối, ROM hông, hạ hông, thân không quá nghiêng, cổ chân đứng yên |

Khoảng mất dấu ngắn hơn 0,4 giây được nội suy; dài hơn thì bỏ rep đó thay vì đoán.

## Nhận xét được đưa ra

| Mã | Định nghĩa vận hành | Căn cứ |
|---|---|---|
| `depth_above_parallel` | Ở điểm thấp nhất, tâm khớp hông vẫn cao hơn tâm khớp gối | Phỏng theo tiêu chí độ sâu của luật thi đấu IPF (bề mặt đùi ở khớp hông thấp hơn đỉnh gối). Dùng tâm khớp thay cho bề mặt cơ thể nên chỉ là xấp xỉ |
| `incomplete_extension` | Góc gối lớn nhất sau rep dưới 160° | Ngưỡng kỹ thuật do nhóm chọn, chưa được chuyên gia xác nhận |

Đây là **mô tả chuyển động, không phải kết luận "sai kỹ thuật"**: squat chưa tới song song vẫn có thể là chủ đích của người tập. Giao diện phải giữ cách diễn đạt này.

## Không đánh giá

| Mã | Lý do |
|---|---|
| `knee_valgus` (gối chụm) | Cần góc quay chính diện |
| `heel_rise` (nhấc gót) | Điểm gót chân ở video nhỏ chưa đủ tin cậy, chưa được kiểm chứng |
| `lumbar_flexion` (cong lưng dưới) | MediaPipe không có điểm nào trên cột sống |

Hệ thống không chẩn đoán y tế và không đánh giá nguy cơ chấn thương.

## Giới hạn

- Mọi ngưỡng trong `squat.py` là giá trị khởi điểm, chưa hiệu chỉnh trên dataset có nhãn.
- Góc 2D sai lệch khi người tập xoay lệch khỏi phương vuông góc với camera. Sai số so với motion capture chưa được đo.
- Chỉ theo dõi một người; có nhiều người trong khung hình thì kết quả không đáng tin.
- Bàn chân cần nằm trong khung hình suốt video.
