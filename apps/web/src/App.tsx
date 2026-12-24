import { Link, Route, Routes } from 'react-router'

import { Layout } from './components/Layout'
import { AnalysisPage } from './pages/AnalysisPage'
import { AuthPage } from './pages/AuthPage'
import { DashboardPage } from './pages/DashboardPage'
import { ExercisePage, ExercisesPage } from './pages/ExercisePages'
import { HistoryPage } from './pages/HistoryPage'
import { ProfilePage } from './pages/ProfilePage'
import { ProgressPage } from './pages/ProgressPage'
import { SessionPage } from './pages/SessionPage'
import { TrainPage } from './pages/TrainPage'
import { StatusPage } from './StatusPage'

function NotFoundPage() {
  return (
    <main className="narrow">
      <h1>Không tìm thấy trang</h1>
      <Link to="/">Về trang chủ</Link>
    </main>
  )
}

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage key="login" mode="login" />} />
      <Route path="/register" element={<AuthPage key="register" mode="register" />} />
      <Route path="/status" element={<StatusPage />} />
      <Route element={<Layout />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/exercises" element={<ExercisesPage />} />
        <Route path="/exercises/:slug" element={<ExercisePage />} />
        <Route path="/train" element={<TrainPage />} />
        <Route path="/analyses/:id" element={<AnalysisPage />} />
        <Route path="/sessions/:id" element={<SessionPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/progress" element={<ProgressPage />} />
        <Route path="/profile" element={<ProfilePage />} />
      </Route>
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
