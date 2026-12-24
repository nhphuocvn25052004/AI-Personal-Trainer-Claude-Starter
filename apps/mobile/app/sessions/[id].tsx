import { useLocalSearchParams } from 'expo-router';

import { SessionScreen } from '../../src/screens/SessionScreen';

export default function SessionScreenRoute() {
  const { id } = useLocalSearchParams<{ id: string }>();
  return <SessionScreen id={id} />;
}
