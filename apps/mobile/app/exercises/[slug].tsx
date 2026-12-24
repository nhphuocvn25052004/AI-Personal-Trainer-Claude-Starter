import { useLocalSearchParams } from 'expo-router';

import { ExerciseScreen } from '../../src/screens/ExerciseScreens';

export default function ExerciseScreenRoute() {
  const { slug } = useLocalSearchParams<{ slug: string }>();
  return <ExerciseScreen slug={slug} />;
}
