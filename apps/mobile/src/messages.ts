import { ApiError, type Schemas } from './api/client';

const errors: Record<string, string> = {
  network: 'Không kết nối được tới máy chủ. Hãy kiểm tra mạng rồi thử lại.',
  rate_limited: 'Bạn thử quá nhiều lần. Hãy đợi một phút rồi thử lại.',
  invalid_credentials: 'Email hoặc mật khẩu không đúng.',
  email_taken: 'Email này đã được đăng ký.',
  not_found: 'Không tìm thấy dữ liệu.',
  session_in_progress: 'Bạn đang có một buổi tập chưa kết thúc.',
  session_ended: 'Buổi tập này đã kết thúc.',
  analysis_used: 'Kết quả này đã được lưu vào một buổi tập.',
  invalid_video: 'Không đọc được video này. Hãy thử quay lại hoặc chọn file khác.',
  video_too_long: 'Video dài quá 60 giây.',
  video_too_large: 'Video lớn quá 50 MB.',
  ai_unavailable: 'Dịch vụ phân tích đang bận hoặc tạm ngưng. Hãy thử lại sau ít phút.',
};

export function errorMessage(error: unknown): string {
  const code = error instanceof ApiError ? error.code : '';
  return errors[code] ?? 'Có lỗi xảy ra. Hãy thử lại.';
}

type Result = Schemas['Analysis']['result'];

export const reasons: Record<NonNullable<Result['reason']>, string> = {
  no_person: 'Không thấy người trong video. Hãy đứng trọn trong khung hình, từ đầu đến bàn chân.',
  low_visibility:
    'Không thấy rõ vai, hông, gối và cổ chân. Hãy lùi xa camera và tập ở nơi đủ sáng.',
  side_view_required: 'Cần quay nghiêng. Hãy đứng quay vai về phía camera.',
  movement_not_recognized: 'Không nhận ra động tác squat hoàn chỉnh nào trong video.',
};

export const observations: Record<Result['observations'][number]['code'], string> = {
  depth_above_parallel: 'Hông chưa xuống ngang gối',
  incomplete_extension: 'Gối chưa duỗi hết khi đứng lên',
};

export const notAssessed: Record<Result['not_assessed'][number], string> = {
  knee_valgus: 'gối chụm vào trong',
  heel_rise: 'nhấc gót chân',
  lumbar_flexion: 'cong lưng dưới',
};

export const goals: Record<NonNullable<Schemas['Me']['goal']>, string> = {
  general_fitness: 'Sức khỏe tổng quát',
  strength: 'Tăng sức mạnh',
  muscle_gain: 'Tăng cơ',
  fat_loss: 'Giảm mỡ',
};

export const muscles: Record<string, string> = {
  quadriceps: 'đùi trước',
  glutes: 'mông',
  hamstrings: 'đùi sau',
  chest: 'ngực',
  triceps: 'tay sau',
  shoulders: 'vai',
  biceps: 'tay trước',
};

export const sessionStatus: Record<Schemas['SessionStatus'], string> = {
  in_progress: 'Đang tập',
  completed: 'Hoàn thành',
  cancelled: 'Đã hủy',
};

export const formatDateTime = (iso: string) =>
  new Intl.DateTimeFormat('vi-VN', { dateStyle: 'medium', timeStyle: 'short' }).format(
    new Date(iso),
  );

export const formatNumber = (value: number) =>
  new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 1 }).format(value);

export const formatWeek = (weekStart: string) => {
  const [, month, day] = weekStart.split('-');
  return `${day}/${month}`;
};
