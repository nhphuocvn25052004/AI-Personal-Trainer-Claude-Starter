import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { Link, Navigate, useLocation } from 'react-router'
import { z } from 'zod'

import { login, register as createAccount, useAuth } from '../auth'
import { Field } from '../components/Field'
import { errorMessage } from '../messages'

const loginSchema = z.object({
  displayName: z.string(),
  email: z.email('Nhập một địa chỉ email hợp lệ.'),
  password: z.string().min(1, 'Nhập mật khẩu.'),
})
const registerSchema = loginSchema.extend({
  displayName: z.string().trim().min(1, 'Nhập tên của bạn.').max(80, 'Tối đa 80 ký tự.'),
  password: z.string().min(10, 'Mật khẩu cần ít nhất 10 ký tự.').max(128, 'Tối đa 128 ký tự.'),
})
type Values = z.infer<typeof loginSchema>

export function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const registering = mode === 'register'
  const status = useAuth((s) => s.status)
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/'
  const queryClient = useQueryClient()
  const { register, handleSubmit, formState } = useForm<Values>({
    resolver: zodResolver(registering ? registerSchema : loginSchema),
    defaultValues: { displayName: '', email: '', password: '' },
  })
  const submit = useMutation({
    mutationFn: (v: Values) =>
      registering ? createAccount(v.email, v.password, v.displayName) : login(v.email, v.password),
    // Không để dữ liệu của người dùng trước lộ sang tài khoản mới đăng nhập.
    onSuccess: () => queryClient.clear(),
  })

  if (status === 'user') return <Navigate to={from} replace />
  const { errors } = formState
  return (
    <main className="narrow">
      <h1>{registering ? 'Tạo tài khoản' : 'Đăng nhập'}</h1>
      <form noValidate onSubmit={handleSubmit((values) => submit.mutate(values))}>
        {registering && (
          <Field
            label="Tên hiển thị"
            autoComplete="name"
            error={errors.displayName?.message}
            {...register('displayName')}
          />
        )}
        <Field
          label="Email"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register('email')}
        />
        <Field
          label="Mật khẩu"
          type="password"
          autoComplete={registering ? 'new-password' : 'current-password'}
          error={errors.password?.message}
          {...register('password')}
        />
        {submit.isError && (
          <p role="alert" className="notice error">
            {errorMessage(submit.error)}
          </p>
        )}
        <button type="submit" className="primary" disabled={submit.isPending}>
          {registering ? 'Tạo tài khoản' : 'Đăng nhập'}
        </button>
      </form>
      <p className="muted">
        {registering ? 'Đã có tài khoản? ' : 'Chưa có tài khoản? '}
        <Link to={registering ? '/login' : '/register'} state={{ from }}>
          {registering ? 'Đăng nhập' : 'Đăng ký'}
        </Link>
      </p>
    </main>
  )
}
