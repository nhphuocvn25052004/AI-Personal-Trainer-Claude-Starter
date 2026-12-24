import { useMutation } from '@tanstack/react-query';
import { Link } from 'expo-router';
import { useState } from 'react';
import { z } from 'zod';

import { login, register } from '../auth';
import { Button, ErrorText, Field, Screen } from '../ui';

const email = z.email('Email không hợp lệ.');
const loginSchema = z.object({ email, password: z.string().min(1, 'Nhập mật khẩu.') });
const registerSchema = z.object({
  email,
  password: z.string().min(10, 'Mật khẩu cần ít nhất 10 ký tự.').max(128, 'Tối đa 128 ký tự.'),
  displayName: z.string().trim().min(1, 'Nhập tên của bạn.').max(80, 'Tối đa 80 ký tự.'),
});

type Errors = { email?: string[]; password?: string[]; displayName?: string[] };

export function AuthScreen({ mode }: { mode: 'login' | 'register' }) {
  const isRegister = mode === 'register';
  const [values, setValues] = useState({ email: '', password: '', displayName: '' });
  const [errors, setErrors] = useState<Errors>({});
  const send = useMutation({
    mutationFn: () =>
      isRegister
        ? register(values.email.trim(), values.password, values.displayName.trim())
        : login(values.email.trim(), values.password),
  });
  const set = (key: keyof typeof values) => (text: string) =>
    setValues((v) => ({ ...v, [key]: text }));

  function submit() {
    const input = { ...values, email: values.email.trim() };
    const result = (isRegister ? registerSchema : loginSchema).safeParse(input);
    setErrors(result.success ? {} : z.flattenError(result.error).fieldErrors);
    if (result.success) send.mutate();
  }

  return (
    <Screen>
      {isRegister && (
        <Field
          label="Tên hiển thị"
          autoComplete="name"
          value={values.displayName}
          onChangeText={set('displayName')}
          error={errors.displayName?.[0]}
        />
      )}
      <Field
        label="Email"
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="email"
        value={values.email}
        onChangeText={set('email')}
        error={errors.email?.[0]}
      />
      <Field
        label="Mật khẩu"
        secureTextEntry
        autoCapitalize="none"
        autoComplete={isRegister ? 'new-password' : 'current-password'}
        value={values.password}
        onChangeText={set('password')}
        error={errors.password?.[0]}
      />
      <ErrorText error={send.error} />
      <Button
        kind="primary"
        title={isRegister ? 'Tạo tài khoản' : 'Đăng nhập'}
        disabled={send.isPending}
        onPress={submit}
      />
      <Link href={isRegister ? '/login' : '/register'} replace>
        {isRegister ? 'Đã có tài khoản? Đăng nhập' : 'Chưa có tài khoản? Đăng ký'}
      </Link>
      <Link href="/status">Trạng thái hệ thống</Link>
    </Screen>
  );
}
