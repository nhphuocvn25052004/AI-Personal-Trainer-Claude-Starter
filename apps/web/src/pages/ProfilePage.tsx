import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import { api, unwrap, type Schemas } from '../api/client'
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

function DeleteAllData({ onDeleted }: { onDeleted: () => void }) {
  const queryClient = useQueryClient()
  const remove = useMutation({
    mutationFn: () => unwrap(api.POST('/v1/me/deletion')),
    onSuccess: async () => {
      await queryClient.resetQueries()
      onDeleted()
    },
  })
  return (
    <details className="card">
      <summary>Xóa toàn bộ dữ liệu</summary>
      <form
        onSubmit={(event) => {
          event.preventDefault()
          event.currentTarget.reset()
          remove.mutate()
        }}
      >
        <p>
          Toàn bộ hồ sơ, giáo án, lịch sử tập và kết quả phân tích sẽ bị xóa vĩnh viễn, không thể
          khôi phục.
        </p>
        <label className="checkbox">
          <input type="checkbox" required /> Tôi hiểu và muốn xóa toàn bộ dữ liệu
        </label>
        {remove.isError && (
          <p role="alert" className="notice error">
            {errorMessage(remove.error)}
          </p>
        )}
        {remove.isSuccess && <p role="status">Đã xóa toàn bộ dữ liệu.</p>}
        <button type="submit" className="danger" disabled={remove.isPending}>
          Xóa vĩnh viễn
        </button>
      </form>
    </details>
  )
}

export function ProfilePage() {
  // Form chỉ đọc giá trị ban đầu một lần, nên phải tạo lại sau khi xóa dữ liệu.
  const [formKey, setFormKey] = useState(0)
  return (
    <>
      <h1>Hồ sơ</h1>
      <QueryView query={useMe()}>{(me) => <ProfileForm key={formKey} me={me} />}</QueryView>
      <DeleteAllData onDeleted={() => setFormKey((k) => k + 1)} />
    </>
  )
}
