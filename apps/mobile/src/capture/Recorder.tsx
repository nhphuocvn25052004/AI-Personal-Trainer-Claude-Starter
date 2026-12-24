import { CameraView, useCameraPermissions } from 'expo-camera';
import { useKeepAwake } from 'expo-keep-awake';
import { useEffect, useRef, useState } from 'react';
import { AppState, Linking, Platform, StyleSheet, Text, View } from 'react-native';

import { Body, Button, ErrorText, Loading } from '../ui';
import { discardVideo } from './files';

const COUNTDOWN_S = 10;
const MAX_RECORDING_S = 60;

type Props = { onVideo: (uri: string) => void; onCancel: () => void };

/** Xin quyền camera đúng lúc cần, xử lý khi bị từ chối hoặc quyền thay đổi trong Cài đặt. */
export function Recorder(props: Props) {
  const [permission, request, refresh] = useCameraPermissions();

  useEffect(() => {
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') void refresh();
    });
    return () => subscription.remove();
  }, [refresh]);

  if (!permission) return <Loading />;
  if (permission.granted) return <Camera {...props} />;
  return (
    <>
      <Body>Ứng dụng cần camera để quay động tác của bạn. Âm thanh không được ghi.</Body>
      {permission.canAskAgain ? (
        <Button kind="primary" title="Cho phép dùng camera" onPress={() => void request()} />
      ) : (
        <>
          <ErrorText error="Quyền camera đang bị tắt. Hãy bật lại trong Cài đặt." />
          <Button title="Mở Cài đặt" onPress={() => void Linking.openSettings()} />
        </>
      )}
      <Button title="Quay lại" onPress={props.onCancel} />
    </>
  );
}

function Camera({ onVideo, onCancel }: Props) {
  useKeepAwake();
  const camera = useRef<CameraView>(null);
  const discard = useRef(false);
  const [ready, setReady] = useState(false);
  const [facing, setFacing] = useState<'front' | 'back'>('front');
  const [phase, setPhase] = useState<'idle' | 'countdown' | 'recording'>('idle');
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState<string>();

  // Rời màn hình khi đang quay: đoạn video dở không được giữ lại.
  useEffect(
    () => () => {
      discard.current = true;
    },
    [],
  );

  useEffect(() => {
    if (phase === 'idle') return;
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') return;
      setError('Quay bị gián đoạn vì ứng dụng chuyển xuống nền. Hãy quay lại từ đầu.');
      if (phase === 'recording') {
        discard.current = true;
        camera.current?.stopRecording();
      }
      setPhase('idle');
    });
    return () => {
      clearInterval(timer);
      subscription.remove();
    };
  }, [phase]);

  useEffect(() => {
    if (phase === 'countdown' && seconds >= COUNTDOWN_S) void record();
  });

  async function record() {
    discard.current = false;
    setSeconds(0);
    setPhase('recording');
    try {
      const video = await camera.current?.recordAsync({
        maxDuration: MAX_RECORDING_S,
        // iOS chỉ áp dụng videoBitrate khi chỉ định codec.
        ...(Platform.OS === 'ios' && { codec: 'avc1' }),
      });
      if (!video) throw new Error('no video');
      if (discard.current) discardVideo(video.uri);
      else onVideo(video.uri);
    } catch {
      if (!discard.current) setError('Không quay được video. Hãy thử lại.');
    }
    setPhase('idle');
  }

  function start() {
    setError(undefined);
    setSeconds(0);
    setPhase('countdown');
  }

  return (
    <>
      <View style={styles.preview}>
        <CameraView
          ref={camera}
          style={StyleSheet.absoluteFill}
          mode="video"
          mute
          facing={facing}
          videoQuality="720p"
          videoBitrate={4_000_000}
          onCameraReady={() => setReady(true)}
          onMountError={() => setError('Không mở được camera trên thiết bị này.')}
        />
        {phase !== 'idle' && (
          <Text accessibilityLiveRegion="polite" style={styles.overlay}>
            {phase === 'countdown'
              ? `Bắt đầu sau ${COUNTDOWN_S - seconds}`
              : `Đang quay ${seconds}/${MAX_RECORDING_S} giây`}
          </Text>
        )}
      </View>
      <ErrorText error={error} />
      {phase === 'idle' && (
        <>
          <Button kind="primary" title="Bắt đầu quay" disabled={!ready} onPress={start} />
          <Button
            title="Đổi camera trước/sau"
            onPress={() => setFacing(facing === 'front' ? 'back' : 'front')}
          />
          <Button title="Quay lại" onPress={onCancel} />
        </>
      )}
      {phase === 'countdown' && <Button title="Hủy" onPress={() => setPhase('idle')} />}
      {phase === 'recording' && (
        <Button kind="primary" title="Dừng quay" onPress={() => camera.current?.stopRecording()} />
      )}
    </>
  );
}

const styles = StyleSheet.create({
  preview: { aspectRatio: 3 / 4, borderRadius: 12, overflow: 'hidden', backgroundColor: '#000' },
  overlay: {
    position: 'absolute',
    alignSelf: 'center',
    top: 16,
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 8,
    overflow: 'hidden',
    backgroundColor: 'rgba(0,0,0,0.7)',
    color: '#fff',
    fontSize: 24,
  },
});
