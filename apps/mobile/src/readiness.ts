import { z } from 'zod';

const readinessSchema = z.object({
  status: z.enum(['ok', 'unavailable']),
  checks: z.record(z.string(), z.enum(['ok', 'unavailable'])),
});

export type Readiness = z.infer<typeof readinessSchema>;

export async function fetchReadiness(signal?: AbortSignal): Promise<Readiness> {
  const baseUrl = process.env.EXPO_PUBLIC_API_URL;
  if (!baseUrl) throw new Error('EXPO_PUBLIC_API_URL is not set');

  const response = await fetch(`${baseUrl}/readyz`, { signal });
  // 503 vẫn là câu trả lời hợp lệ: API sống nhưng có phụ thuộc chưa sẵn sàng.
  if (!response.ok && response.status !== 503) {
    throw new Error(`Unexpected status ${response.status}`);
  }
  return readinessSchema.parse(await response.json());
}
