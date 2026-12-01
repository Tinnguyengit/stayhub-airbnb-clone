import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import '@fontsource/be-vietnam-pro/400.css'
import '@fontsource/be-vietnam-pro/500.css'
import '@fontsource/be-vietnam-pro/600.css'
import '@fontsource/be-vietnam-pro/700.css'
import '@fontsource/be-vietnam-pro/800.css'
import { AuthProvider } from './context/AuthContext'
import { PrefsProvider } from './i18n'
import App from './App'
import './index.css'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <PrefsProvider>
      <AuthProvider>
        <App />
        <Toaster position="top-center" toastOptions={{ duration: 3500, className: 'stayhub-toast', style: { borderRadius: '14px', fontFamily: 'Be Vietnam Pro' } }} />
      </AuthProvider>
      </PrefsProvider>
    </BrowserRouter>
  </StrictMode>,
)
