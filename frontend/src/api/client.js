import axios from 'axios'

// Khi deploy (Render), địa chỉ backend được truyền vào lúc build qua VITE_API_URL hoặc VITE_API_HOST
const host = import.meta.env.VITE_API_HOST
export const API_URL = import.meta.env.VITE_API_URL || (host ? `https://${host.replace(/^https?:\/\//, '')}/api` : '/api')

const TOKEN_KEY = 'stayhub.tokens'

export const tokenStore = {
  get() {
    try { return JSON.parse(localStorage.getItem(TOKEN_KEY)) || null } catch { return null }
  },
  set(tokens) { localStorage.setItem(TOKEN_KEY, JSON.stringify(tokens)) },
  clear() { localStorage.removeItem(TOKEN_KEY) },
}

const api = axios.create({ baseURL: API_URL })

// Gắn access token vào mọi request
api.interceptors.request.use((config) => {
  const t = tokenStore.get()
  if (t?.access) config.headers.Authorization = `Bearer ${t.access}`
  return config
})

// Khi access token hết hạn (401) → dùng refresh token lấy token mới rồi gửi lại request
let refreshing = null
api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    const tokens = tokenStore.get()
    const isAuthCall = original?.url?.includes('/auth/login') || original?.url?.includes('/auth/refresh')
    if (error.response?.status === 401 && tokens?.refresh && !original._retry && !isAuthCall) {
      original._retry = true
      try {
        refreshing = refreshing || axios.post(`${API_URL}/auth/refresh/`, { refresh: tokens.refresh })
        const { data } = await refreshing
        tokenStore.set({ access: data.access, refresh: data.refresh || tokens.refresh })
        original.headers.Authorization = `Bearer ${data.access}`
        return api(original)
      } catch (e) {
        tokenStore.clear()
        window.dispatchEvent(new Event('auth:logout'))
        return Promise.reject(e)
      } finally {
        refreshing = null
      }
    }
    return Promise.reject(error)
  },
)

/** Lấy thông báo lỗi dễ đọc từ response của DRF */
export function errorMessage(err, fallback = 'Đã có lỗi xảy ra') {
  const data = err?.response?.data
  if (!data) return err?.message || fallback
  if (typeof data === 'string') return fallback
  if (data.detail) return data.detail
  const first = Object.entries(data)[0]
  if (first) {
    const [field, msg] = first
    const text = Array.isArray(msg) ? msg[0] : typeof msg === 'object' ? JSON.stringify(msg) : msg
    return field === 'non_field_errors' ? text : `${text}`
  }
  return fallback
}

// Sau khi chủ nhà / quản trị viên thao tác (xếp phòng, phản hồi, duyệt...) -> làm mới số đếm trên menu
api.interceptors.response.use((res) => {
  const m = res.config?.method
  if (m && m !== 'get' && /\/(host|admin|reviews)\//.test(res.config.url || '')) window.dispatchEvent(new Event('stayhub:refresh-badges'))
  return res
})

export default api
