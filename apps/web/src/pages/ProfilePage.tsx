import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import { api, unwrap, type Schemas } from '../api/client'
import { forgetSession } from '../auth'
import { Field } from '../components/Field'
import { QueryView } from '../components/QueryView'
import { errorMessage, goals } from '../messages'
import { useMe } from '../queries'

const optionalNumber = (min: number, max: number) =>
  z
    .string()
    .refine((v) => v === '' || (Number(v) >= min && Number(v) <= max), `Nhập từ ${min} đến ${max}.`)

const schema = z.object({
  displayName: z.string().trim().min(1, 'Nhập tên của bạn.').max(80, 'Tối đa 80 ký tự.'),
  height: optionalNumber(50, 272),
  weight: optionalNumber(20, 500),
  goal: z.enum(['', 'general_fitness', 'strength', 'muscle_gain', 'fat_loss']),
})
type Values = z.infer<typeof schema>

function ProfileForm({ me }: { me: Schemas['Me'] }) {
  const queryClient = useQueryClient()
  const { register, handleSubmit, formState } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: {
      displayName: me.display_name,
      height: me.height_cm?.toString() ?? '',
      weight: me.weight_kg?.toString() ?? '',
      goal: me.goal ?? '',
    },
  })
  const save = useMutation({
    mutationFn: (v: Values) =>
      unwrap(
        api.PUT('/v1/me', {
          body: {
            display_name: v.displayName,
            height_cm: v.height === '' ? null : Number(v.height),
            weight_kg: v.weight === '' ? null : Number(v.weight),
            goal: v.goal === '' ? null : v.goal,
          },
        }),
      ),
    onSuccess: (updated) => queryClient.setQueryData(['me'], updated),
  })
  const { errors } = formState
  return (
    <form className="card" noValidate onSubmit={handleSubmit((v) => save.mutate(v))}>
      <p className="muted">{me.email}</p>
      <Field
        label="Tên hiển thị"
        error={errors.displayName?.message}
        {...register('displayName')}
      />
      <Field
        label="Chiều cao (cm)"
        type="number"
        step="0.1"
        error={errors.height?.message}
        {...register('height')}
      />
      <Field
        label="Cân nặng (kg)"
        type="number"
        step="0.1"
        error={errors.weight?.message}
        {...register('weight')}
      />
      <div className="field">
        <label htmlFor="goal">Mục tiêu</label>
        <select id="goal" {...register('goal')}>
          <option value="">Chưa chọn</option>
          {Object.entries(goals).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      {save.isError && (
        <p role="alert" className="notice error">
          {errorMessage(save.error)}
        </p>
      )}
      {save.isSuccess && <p role="status">Đã lưu hồ sơ.</p>}
      <button type="submit" className="primary" disabled={save.isPending}>
        Lưu hồ sơ
      </button>
    </form>
  )
}

function DeleteAccount() {
  const queryClient = useQueryClient()
  const [password, setPassword] = useState('')
  const remove = useMutation({
    mutationFn: () => unwrap(api.POST('/v1/me/deletion', { body: { password } })),
    onSuccess: () => {
      forgetSession()
      queryClient.clear()
    },
  })
  function submit(event: FormEvent) {
    event.preventDefault()
    remove.mutate()
  }
  return (
    <details className="card">
      <summary>Xóa tài khoản</summary>
      <form onSubmit={submit}>
        <p>
          Toàn bộ hồ sơ, lịch sử tập và kết quả phân tích sẽ bị xóa vĩnh viễn, không thể khôi phục.
        </p>
        <Field
          label="Nhập mật khẩu để xác nhận"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={remove.isError ? errorMessage(remove.error) : undefined}
        />
        <button type="submit" className="danger" disabled={remove.isPending}>
          Xóa vĩnh viễn tài khoản
        </button>
      </form>
    </details>
  )
}

export function ProfilePage() {
  return (
    <>
      <h1>Hồ sơ</h1>
      <QueryView query={useMe()}>{(me) => <ProfileForm me={me} />}</QueryView>
      <DeleteAccount />
    </>
  )
}
