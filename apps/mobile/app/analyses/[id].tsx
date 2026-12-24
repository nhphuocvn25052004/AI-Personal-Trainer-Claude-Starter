import { useLocalSearchParams } from 'expo-router';

import { AnalysisScreen } from '../../src/screens/AnalysisScreen';

export default function AnalysisScreenRoute() {
  const { id } = useLocalSearchParams<{ id: string }>();
  return <AnalysisScreen id={id} />;
}
