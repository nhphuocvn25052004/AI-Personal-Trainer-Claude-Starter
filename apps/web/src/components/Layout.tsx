import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Navigate, NavLink, Outlet, useLocation } from 'react-router'

import { logout, restoreSession, useAuth } from '../auth'
import { errorMessage } from '../messages'

const links = [
  ['/', 'Tổng quan'],
  ['/exercises', 'Bài tập'],
  ['/train', 'Phân tích'],
  ['/history', 'Lịch sử'],
  ['/progress', 'Tiến độ'],
  ['/profile', 'Hồ sơ'],
] as const

export function Layout() {
  const status = useAuth((s) => s.status)
  const location = useLocation()
  const queryClient = useQueryClient()
  const signOut = useMutation({ mutationFn: logout, onSuccess: () => queryClient.clear() })

  if (status === 'loading') return <p role="status">Đang tải…</p>
  if (status === 'error') {
    return (
      <main role="alert" className="narrow">
        <p>{errorMessage(null)}</p>
        <button type="button" onClick={() => void restoreSession()}>
          Thử lại
        </button>
      </main>
    )
  }
  if (status === 'guest')
    return <Navigate to="/login" replace state={{ from: location.pathname }} />

  return (
    <>
      <header className="topbar">
        <span className="brand">AI Personal Trainer</span>
        <nav aria-label="Chính">
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === '/'}>
              {label}
            </NavLink>
          ))}
        </nav>
        <button type="button" className="quiet" onClick={() => signOut.mutate()}>
          Đăng xuất
        </button>
      </header>
      {signOut.isError && (
        <p role="alert" className="notice error">
          {errorMessage(signOut.error)}
        </p>
      )}
      <main>
        <Outlet />
      </main>
    </>
  )
}
