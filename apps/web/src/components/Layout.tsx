import { NavLink, Outlet } from 'react-router'

const links = [
  ['/', 'Tổng quan'],
  ['/exercises', 'Bài tập'],
  ['/train', 'Phân tích'],
  ['/history', 'Lịch sử'],
  ['/progress', 'Tiến độ'],
  ['/profile', 'Hồ sơ'],
] as const

export function Layout() {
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
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
