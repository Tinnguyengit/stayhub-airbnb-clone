import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { tokenStore } from '../api/client'
import { authApi } from '../api/services'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  // Khôi phục phiên đăng nhập từ token đã lưu
  useEffect(() => {
    if (!tokenStore.get()) { setLoading(false); return }
    authApi.me().then(setUser).catch(() => tokenStore.clear()).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    const onLogout = () => setUser(null)
    window.addEventListener('auth:logout', onLogout)
    return () => window.removeEventListener('auth:logout', onLogout)
  }, [])

  const login = useCallback(async (email, password, role) => {
    const data = await authApi.login(email, password, role)
    tokenStore.set({ access: data.access, refresh: data.refresh })
    setUser(data.user)
    return data.user
  }, [])

  const register = useCallback(async (payload) => {
    const data = await authApi.register(payload)
    tokenStore.set({ access: data.access, refresh: data.refresh })
    setUser(data.user)
    return data.user
  }, [])

  const logout = useCallback(async () => {
    const t = tokenStore.get()
    try { if (t?.refresh) await authApi.logout(t.refresh) } catch { /* bỏ qua */ }
    tokenStore.clear()
    setUser(null)
  }, [])

  const value = {
    user, setUser, loading, login, register, logout,
    isGuest: user?.role === 'guest',
    isHost: user?.role === 'host',
    isAdmin: user?.role === 'admin',
  }
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = () => useContext(AuthContext)
