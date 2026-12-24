import { Component, type ReactNode } from 'react'

type Props = { children: ReactNode }

/** Chặn lỗi render để người dùng không thấy trang trắng. React vẫn tự ghi lỗi ra console. */
export class ErrorBoundary extends Component<Props, { failed: boolean }> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <main role="alert">
        <h1>Đã xảy ra lỗi</h1>
        <button type="button" onClick={() => window.location.reload()}>
          Tải lại trang
        </button>
      </main>
    )
  }
}
