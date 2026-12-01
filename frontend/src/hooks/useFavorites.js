import { useCallback, useEffect, useState } from 'react'

const KEY = 'stayhub.favorites'
const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || [] } catch { return [] } }

/** Danh sách phòng yêu thích lưu trên trình duyệt (tiện ích cá nhân, không cần server). */
export default function useFavorites() {
  const [ids, setIds] = useState(read)
  useEffect(() => {
    const sync = () => setIds(read())
    window.addEventListener('favorites:change', sync)
    return () => window.removeEventListener('favorites:change', sync)
  }, [])
  const toggle = useCallback((id) => {
    const next = read().includes(id) ? read().filter((x) => x !== id) : [...read(), id]
    try { localStorage.setItem(KEY, JSON.stringify(next)) } catch { /* bỏ qua */ }
    window.dispatchEvent(new Event('favorites:change'))
  }, [])
  return { ids, has: (id) => ids.includes(id), toggle }
}
