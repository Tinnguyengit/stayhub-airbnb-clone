import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'

/**
 * Tùy chọn hiển thị: ngôn ngữ (vi / en) và giao diện (sáng / tối / theo hệ thống).
 * `tr(vi, en)` trả về chuỗi theo ngôn ngữ hiện tại; App đăng ký context nên khi đổi ngôn ngữ
 * toàn bộ cây giao diện được vẽ lại.
 */
const LANG_KEY = 'stayhub.lang'
const THEME_KEY = 'stayhub.theme'

const read = (k, d) => { try { return localStorage.getItem(k) || d } catch { return d } }
const write = (k, v) => { try { localStorage.setItem(k, v) } catch { /* bỏ qua */ } }

let current = read(LANG_KEY, 'vi')   // mặc định tiếng Việt
if (current !== 'en') current = 'vi'

export const tr = (vi, en) => (current === 'en' ? en : vi)
export const getLang = () => current

const PrefsContext = createContext(null)

function systemDark() {
  return typeof window !== 'undefined' && window.matchMedia?.('(prefers-color-scheme: dark)').matches
}

export function PrefsProvider({ children }) {
  const [lang, setLangState] = useState(current)
  const [theme, setThemeState] = useState(() => read(THEME_KEY, 'system'))
  const [sysDark, setSysDark] = useState(systemDark)

  useEffect(() => {
    const m = window.matchMedia('(prefers-color-scheme: dark)')
    const fn = () => setSysDark(m.matches)
    m.addEventListener('change', fn)
    return () => m.removeEventListener('change', fn)
  }, [])

  const dark = theme === 'dark' || (theme === 'system' && sysDark)
  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    document.documentElement.style.colorScheme = dark ? 'dark' : 'light'
  }, [dark])
  useEffect(() => { document.documentElement.lang = lang }, [lang])

  const setLang = useCallback((l) => { current = l === 'en' ? 'en' : 'vi'; write(LANG_KEY, current); setLangState(current) }, [])
  const setTheme = useCallback((t) => { write(THEME_KEY, t); setThemeState(t) }, [])
  const value = useMemo(() => ({ lang, setLang, theme, setTheme, dark }), [lang, setLang, theme, setTheme, dark])
  return <PrefsContext.Provider value={value}>{children}</PrefsContext.Provider>
}

export const usePrefs = () => useContext(PrefsContext)
