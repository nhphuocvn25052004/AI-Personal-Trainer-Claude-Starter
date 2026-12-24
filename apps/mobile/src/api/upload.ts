import { File, UploadType } from 'expo-file-system';

import { ApiError, apiUrl, errorCode, withSession, type Schemas } from './client';

/**
 * Gửi video đi phân tích. Chỉ gọi sau khi người dùng đã đồng ý.
 * Dùng upload native vì fetch của Expo nạp cả file vào bộ nhớ JavaScript.
 */
export async function uploadSquat(
  uri: string,
  onProgress: (fraction: number) => void,
): Promise<Schemas['Analysis']> {
  let result;
  try {
    result = await withSession(
      (headers) =>
        new File(uri).upload(apiUrl('/v1/analyses'), {
          headers,
          uploadType: UploadType.MULTIPART,
          fieldName: 'video',
          mimeType: 'video/mp4',
          parameters: { exercise: 'squat', consent: 'true' },
          onProgress: ({ bytesSent, totalBytes }) => {
            if (totalBytes > 0) onProgress(bytesSent / totalBytes);
          },
        }),
      async ({ status, body }) => status === 401 && errorCode(body) === 'unauthorized',
    );
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError('network');
  }
  if (result.status !== 201) throw new ApiError(errorCode(result.body));
  return JSON.parse(result.body) as Schemas['Analysis'];
}
