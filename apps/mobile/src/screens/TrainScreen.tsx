import { useMutation, useQueryClient } from '@tanstack/react-query';
import { launchImageLibraryAsync } from 'expo-image-picker';
import { router } from 'expo-router';
import { useEffect, useState } from 'react';
import { StyleSheet, Switch, Text, View } from 'react-native';

import { uploadSquat } from '../api/upload';
import { Recorder } from '../capture/Recorder';
import { discardVideo, videoSize } from '../capture/files';
import { formatNumber } from '../messages';
import { Body, Button, Card, ErrorText, Heading, Screen } from '../ui';

const MAX_BYTES = 50 * 1024 * 1024;
const CONSENT =
  'Tôi đồng ý gửi video này lên máy chủ để phân tích. Video bị xóa ngay sau khi xử lý, chỉ kết quả được lưu.';

export function TrainScreen() {
  const [recording, setRecording] = useState(false);
  const [video, setVideo] = useState<string | null>(null);
  const [pickError, setPickError] = useState<string>();

  // Xóa bản tạm khi chọn video khác hoặc rời màn hình.
  useEffect(() => (video === null ? undefined : () => discardVideo(video)), [video]);

  async function pick() {
    setPickError(undefined);
    try {
      const result = await launchImageLibraryAsync({ mediaTypes: ['videos'] });
      if (!result.canceled) setVideo(result.assets[0].uri);
    } catch {
      setPickError('Không mở được thư viện video.');
    }
  }

  if (video !== null) {
    return (
      <Screen>
        <SendVideo uri={video} onReset={() => setVideo(null)} />
      </Screen>
    );
  }
  if (recording) {
    return (
      <Screen>
        <Recorder
          onVideo={(uri) => {
            setRecording(false);
            setVideo(uri);
          }}
          onCancel={() => setRecording(false)}
        />
      </Screen>
    );
  }
  return (
    <Screen>
      <Card>
        <Heading>Cách quay</Heading>
        <Body>• Đặt điện thoại đứng yên, cao ngang hông, quay từ bên hông của bạn.</Body>
        <Body>• Đứng trọn trong khung hình, từ đầu đến bàn chân, chỉ một người.</Body>
        <Body>• Video dài tối đa 60 giây, không ghi âm thanh.</Body>
      </Card>
      <Button kind="primary" title="Quay video" onPress={() => setRecording(true)} />
      <Button title="Chọn video có sẵn" onPress={() => void pick()} />
      <ErrorText error={pickError} />
    </Screen>
  );
}

function SendVideo({ uri, onReset }: { uri: string; onReset: () => void }) {
  const queryClient = useQueryClient();
  const [size] = useState(() => videoSize(uri));
  const [consent, setConsent] = useState(false);
  const [sent, setSent] = useState(0);
  const analyze = useMutation({
    mutationFn: () => uploadSquat(uri, setSent),
    onSuccess: async (analysis) => {
      queryClient.setQueryData(['analyses', analysis.id], analysis);
      await queryClient.invalidateQueries({ queryKey: ['analyses', 'list'] });
      router.replace(`/analyses/${analysis.id}`);
    },
  });
  const tooLarge = size > MAX_BYTES;

  return (
    <Card>
      <Heading>Video đã sẵn sàng</Heading>
      <Body muted>Dung lượng {formatNumber(size / 1024 / 1024)} MB</Body>
      {tooLarge && <ErrorText error="Video lớn quá 50 MB. Hãy chọn video ngắn hơn." />}
      <View style={styles.consent}>
        <Switch accessibilityLabel={CONSENT} value={consent} onValueChange={setConsent} />
        <Text style={styles.consentText}>{CONSENT}</Text>
      </View>
      {analyze.isPending && (
        <Text accessibilityLiveRegion="polite">
          {sent < 1
            ? `Đang gửi video ${Math.round(sent * 100)}%`
            : 'Đang phân tích, có thể mất đến một phút…'}
        </Text>
      )}
      <ErrorText error={analyze.error} />
      <Button
        kind="primary"
        title={analyze.isError ? 'Thử lại' : 'Phân tích'}
        disabled={!consent || tooLarge || analyze.isPending}
        onPress={() => {
          setSent(0);
          analyze.mutate();
        }}
      />
      <Button title="Chọn video khác" disabled={analyze.isPending} onPress={onReset} />
    </Card>
  );
}

const styles = StyleSheet.create({
  consent: { flexDirection: 'row', gap: 12, alignItems: 'center' },
  consentText: { flex: 1, fontSize: 15, lineHeight: 21 },
});
