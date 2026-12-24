/** Đọc số lần và mức tạ người dùng nhập (chấp nhận dấu phẩy thập phân); null nếu không hợp lệ. */
export function parseSet(reps: string, weight: string) {
  const count = Number(reps);
  if (reps.trim() === '' || !Number.isInteger(count) || count < 0 || count > 1000) return null;
  if (weight.trim() === '') return { reps: count, weight_kg: null };
  const kg = Number(weight.replace(',', '.'));
  return kg >= 0 && kg <= 999 ? { reps: count, weight_kg: kg } : null;
}
