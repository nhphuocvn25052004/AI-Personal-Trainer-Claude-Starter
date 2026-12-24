import type { UseQueryResult } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  type TextInputProps,
} from 'react-native';

import { errorMessage } from './messages';

// Cùng bảng màu với apps/web/src/styles.css (chế độ sáng).
export const colors = {
  bg: '#f5f7f9',
  surface: '#ffffff',
  text: '#15181b',
  muted: '#575e66',
  border: '#d9dde2',
  accent: '#1a62bd',
  danger: '#b3261e',
};

export function Screen({ children }: { children: ReactNode }) {
  return (
    <ScrollView
      style={{ backgroundColor: colors.bg }}
      contentContainerStyle={styles.screen}
      keyboardShouldPersistTaps="handled"
      automaticallyAdjustKeyboardInsets
    >
      {children}
    </ScrollView>
  );
}

export const Card = ({ children }: { children: ReactNode }) => (
  <View style={styles.card}>{children}</View>
);

export const Heading = ({ children }: { children: ReactNode }) => (
  <Text accessibilityRole="header" style={styles.heading}>
    {children}
  </Text>
);

export const Body = ({ children, muted }: { children: ReactNode; muted?: boolean }) => (
  <Text style={[styles.body, muted && { color: colors.muted }]}>{children}</Text>
);

export function ErrorText({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <Text accessibilityRole="alert" style={[styles.body, { color: colors.danger }]}>
      {typeof error === 'string' ? error : errorMessage(error)}
    </Text>
  );
}

export function Button({
  title,
  onPress,
  kind = 'secondary',
  disabled = false,
  label,
}: {
  title: string;
  onPress: () => void;
  kind?: 'primary' | 'secondary' | 'danger';
  disabled?: boolean;
  label?: string;
}) {
  const filled = kind !== 'secondary';
  const color = kind === 'danger' ? colors.danger : colors.accent;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label ?? title}
      accessibilityState={{ disabled }}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        { borderColor: color, backgroundColor: filled ? color : colors.surface },
        (pressed || disabled) && { opacity: 0.55 },
      ]}
    >
      <Text style={[styles.buttonText, { color: filled ? '#ffffff' : color }]}>{title}</Text>
    </Pressable>
  );
}

export function Field({
  label,
  error,
  ...input
}: { label: string; error?: string } & Omit<TextInputProps, 'style'>) {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        accessibilityLabel={label}
        style={[styles.input, error !== undefined && { borderColor: colors.danger }]}
        {...input}
      />
      <ErrorText error={error} />
    </View>
  );
}

/** Chọn một trong vài lựa chọn. */
export function Choice<T extends string | number>({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: T | null;
  options: readonly { value: T; label: string }[];
  onChange: (value: T) => void;
}) {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <View accessibilityRole="radiogroup" accessibilityLabel={label} style={styles.wrap}>
        {options.map((option) => {
          const checked = option.value === value;
          return (
            <Pressable
              key={option.value}
              accessibilityRole="radio"
              accessibilityLabel={option.label}
              accessibilityState={{ checked }}
              onPress={() => onChange(option.value)}
              style={[styles.chip, checked && styles.chipOn]}
            >
              <Text style={{ color: checked ? '#ffffff' : colors.text }}>{option.label}</Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

export function Stats({ items }: { items: [label: string, value: string | number][] }) {
  return (
    <View style={styles.wrap}>
      {items.map(([label, value]) => (
        <View key={label} accessible style={styles.stat}>
          <Text style={styles.label}>{label}</Text>
          <Text style={styles.statValue}>{value}</Text>
        </View>
      ))}
    </View>
  );
}

export const Loading = () => <ActivityIndicator accessibilityLabel="Đang tải" />;

export function QueryView<T>({
  query,
  children,
}: {
  query: UseQueryResult<T>;
  children: (data: T) => ReactNode;
}) {
  if (query.data !== undefined) return children(query.data);
  if (query.isPending) return <Loading />;
  return (
    <>
      <ErrorText error={query.error} />
      <Button title="Thử lại" onPress={() => void query.refetch()} />
    </>
  );
}

const styles = StyleSheet.create({
  screen: { padding: 16, gap: 16, paddingBottom: 48 },
  card: {
    padding: 16,
    gap: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
  heading: { fontSize: 18, fontWeight: '600', color: colors.text },
  body: { fontSize: 16, lineHeight: 23, color: colors.text },
  button: {
    minHeight: 48,
    paddingHorizontal: 16,
    borderRadius: 8,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  buttonText: { fontSize: 16, fontWeight: '600' },
  field: { gap: 6 },
  label: { fontSize: 14, color: colors.muted },
  input: {
    minHeight: 48,
    paddingHorizontal: 12,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface,
    color: colors.text,
    fontSize: 16,
  },
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: {
    minHeight: 44,
    justifyContent: 'center',
    paddingHorizontal: 14,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
  chipOn: { backgroundColor: colors.accent, borderColor: colors.accent },
  stat: { minWidth: '45%', flexGrow: 1 },
  statValue: { fontSize: 26, fontWeight: '700', color: colors.text },
});
