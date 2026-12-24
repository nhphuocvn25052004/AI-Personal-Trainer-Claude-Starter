import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { z } from 'zod';

import { api, unwrap, type Schemas } from '../api/client';
import { forgetSession } from '../auth';
import { goals } from '../messages';
import { useMe } from '../queries';
import { Body, Button, Card, Choice, ErrorText, Field, Heading, QueryView, Screen } from '../ui';

type Goal = NonNullable<Schemas['Me']['goal']>;
const goalOptions = (Object.keys(goals) as Goal[]).map((value) => ({ value, label: goals[value] }));

const optionalNumber = (min: number, max: number) =>
  z
    .string()
    .transform((v) => (v.trim() === '' ? null : Number(v.replace(',', '.'))))
    .refine((v) => v === null || (v >= min && v <= max), `Nhập từ ${min} đến ${max}.`);

const schema = z.object({
  display_name: z.string().trim().min(1, 'Nhập tên của bạn.').max(80, 'Tối đa 80 ký tự.'),
  height_cm: optionalNumber(50, 272),
  weight_kg: optionalNumber(20, 500),
});

function ProfileForm({ me }: { me: Schemas['Me'] }) {
  const queryClient = useQueryClient();
  const [name, setName] = useState(me.display_name);
  const [height, setHeight] = useState(me.height_cm?.toString() ?? '');
  const [weight, setWeight] = useState(me.weight_kg?.toString() ?? '');
  const [goal, setGoal] = useState(me.goal);
  const [errors, setErrors] = useState<Partial<Record<keyof z.infer<typeof schema>, string[]>>>({});
  const save = useMutation({
    mutationFn: (body: Schemas['ProfileRequest']) => unwrap(api.PUT('/v1/me', { body })),
    onSuccess: (updated) => queryClient.setQueryData(['me'], updated),
  });

  function submit() {
    const input = { display_name: name, height_cm: height, weight_kg: weight };
    const result = schema.safeParse(input);
    setErrors(result.success ? {} : z.flattenError(result.error).fieldErrors);
    if (result.success) save.mutate({ ...result.data, goal });
  }

  return (
    <Card>
      <Body muted>{me.email}</Body>
      <Field
        label="Tên hiển thị"
        value={name}
        onChangeText={setName}
        error={errors.display_name?.[0]}
      />
      <Field
        label="Chiều cao (cm)"
        keyboardType="decimal-pad"
        value={height}
        onChangeText={setHeight}
        error={errors.height_cm?.[0]}
      />
      <Field
        label="Cân nặng (kg)"
        keyboardType="decimal-pad"
        value={weight}
        onChangeText={setWeight}
        error={errors.weight_kg?.[0]}
      />
      <Choice label="Mục tiêu" value={goal} options={goalOptions} onChange={setGoal} />
      <ErrorText error={save.error} />
      {save.isSuccess && <Body>Đã lưu hồ sơ.</Body>}
      <Button kind="primary" title="Lưu hồ sơ" disabled={save.isPending} onPress={submit} />
    </Card>
  );
}

function DeleteAccount() {
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState('');
  const remove = useMutation({
    mutationFn: () => unwrap(api.POST('/v1/me/deletion', { body: { password } })),
    onSuccess: forgetSession,
  });
  if (!open) return <Button title="Xóa tài khoản" onPress={() => setOpen(true)} />;
  return (
    <Card>
      <Heading>Xóa tài khoản</Heading>
      <Body>
        Toàn bộ hồ sơ, lịch sử tập và kết quả phân tích sẽ bị xóa vĩnh viễn, không thể khôi phục.
      </Body>
      <Field
        label="Nhập mật khẩu để xác nhận"
        secureTextEntry
        autoCapitalize="none"
        autoComplete="current-password"
        value={password}
        onChangeText={setPassword}
      />
      <ErrorText error={remove.error} />
      <Button
        kind="danger"
        title="Xóa vĩnh viễn tài khoản"
        disabled={password === '' || remove.isPending}
        onPress={() => remove.mutate()}
      />
    </Card>
  );
}

export function ProfileScreen() {
  return (
    <Screen>
      <QueryView query={useMe()}>{(me) => <ProfileForm me={me} />}</QueryView>
      <DeleteAccount />
    </Screen>
  );
}
