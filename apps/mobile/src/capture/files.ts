import { File } from 'expo-file-system';

/** Xóa bản sao tạm của video; không báo lỗi vì hệ điều hành cũng tự dọn thư mục cache. */
export function discardVideo(uri: string) {
  try {
    new File(uri).delete();
  } catch {
    // File đã bị xóa.
  }
}

export const videoSize = (uri: string) => new File(uri).size;
