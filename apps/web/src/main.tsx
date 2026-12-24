import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'

import { ApiError } from './api/client'
import { App } from './App'
import { restoreSession } from './auth'
import { ErrorBoundary } from './ErrorBoundary'
import './styles.css'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Chỉ thử lại lỗi tạm thời; 404 hay lỗi dữ liệu thử lại cũng vô ích.
      retry: (count, error) =>
        count < 2 && error instanceof ApiError && ['network', 'unavailable'].includes(error.code),
    },
  },
})

void restoreSession()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </QueryClientProvider>
    </ErrorBoundary>
  </StrictMode>,
)
