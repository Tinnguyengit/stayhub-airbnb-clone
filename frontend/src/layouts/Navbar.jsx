import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { CalendarDays, House, LayoutDashboard, LogOut, Menu, Monitor, Moon, ShieldCheck, Sun, User } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import NotificationBell from '../components/NotificationBell'
import { tr, usePrefs } from '../i18n'

export function Logo({ light = false }) {
  return (
    <Link to="/" className="flex items-center gap-2">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-pink-600 text-white shadow-md shadow-brand-600/30"><House className="h-5 w-5" /></span>
      <span className={`text-xl font-extrabold tracking-tight ${light ? 'text-white' : 'text-stone-900'}`}>Stay<span className="text-brand-600">Hub</span></span>
    </Link>
  )
}

export default function Navbar({ wide = false } = {}) {
  const { user, loading, logout, isHost, isAdmin, isGuest } = useAuth()
  const [open, setOpen] = useState(false)
  const [scrolled, setScrolled] = useState(false)
  const ref = useRef(null)
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8)
    onScroll(); window.addEventListener('scroll', onScroll)
    return () => window.removeEventListener('scroll', onScroll)
  }, [])
  const navigate = useNavigate()

  useEffect(() => {
    const close = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false)
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [])

  const item = 'flex items-center gap-2 px-4 py-2 text-sm hover:bg-stone-50'
  return (
    <header className={`sticky top-0 z-40 transition-all ${scrolled ? 'border-b border-stone-200/70 bg-white/80 shadow-sm backdrop-blur-xl' : 'bg-transparent'}`}>
      <div className={`${wide ? 'mx-auto w-full max-w-[1760px] px-4 sm:px-6 lg:px-8' : 'container-page'} flex h-[72px] items-center justify-between`}>
        <Logo />
        <nav className="hidden items-center gap-1 md:flex">
          <NavLink to="/" end className={({ isActive }) => `btn-ghost rounded-full ${isActive ? 'bg-stone-900/5 text-stone-900' : 'text-stone-600'}`}>{tr('Khám phá', 'Explore')}</NavLink>
          {isGuest && <NavLink to="/my-bookings" className={({ isActive }) => `btn-ghost rounded-full ${isActive ? 'bg-stone-900/5 text-stone-900' : 'text-stone-600'}`}>{tr('Chuyến đi của tôi', 'My trips')}</NavLink>}
          {isHost && <NavLink to="/host" className="btn-ghost rounded-full">{tr('Quản lý cho thuê', 'Hosting')}</NavLink>}
          {isAdmin && <NavLink to="/admin" className="btn-ghost rounded-full">{tr('Trang quản trị', 'Admin')}</NavLink>}
        </nav>
        <div className="flex items-center gap-1.5 sm:gap-2">
        <PrefButtons />
        {user && <NotificationBell />}
        <div className="relative" ref={ref}>
          {user ? (
            <button onClick={() => setOpen(!open)} className="flex items-center gap-2 rounded-full border border-stone-300 bg-white py-1 pl-3 pr-1 transition hover:shadow-md">
              <Menu className="h-4 w-4" />
              <span className="flex h-8 w-8 items-center justify-center rounded-full bg-gradient-to-br from-stone-700 to-stone-900 text-sm font-semibold text-white">
                {user.full_name?.split(' ').pop()?.[0] || 'U'}
              </span>
            </button>
          ) : loading ? <div className="h-10 w-20" /> : (
            <div className="flex gap-2">
              <Link to="/login" className="btn-primary rounded-full px-4 sm:hidden">{tr('Đăng nhập', 'Log in')}</Link>
              <Link to="/login" className="btn-ghost hidden rounded-full sm:inline-flex">{tr('Đăng nhập', 'Log in')}</Link>
              <Link to="/register" className="btn-primary hidden rounded-full px-5 sm:inline-flex">{tr('Đăng ký', 'Sign up')}</Link>
            </div>
          )}
          {open && user && (
            <div className="absolute right-0 mt-2 w-64 overflow-hidden rounded-2xl border border-stone-200 bg-white py-2 shadow-[var(--shadow-lift)]" onClick={() => setOpen(false)}>
              <div className="border-b border-stone-100 px-4 pb-2">
                <p className="truncate font-semibold">{user.full_name}</p>
                <p className="truncate text-xs text-stone-500">{user.email}</p>
              </div>
              {isGuest && <Link to="/my-bookings" className={item}><CalendarDays className="h-4 w-4" />{tr('Chuyến đi của tôi', 'My trips')}</Link>}
              {isHost && <Link to="/host" className={item}><LayoutDashboard className="h-4 w-4" />{tr('Quản lý cho thuê', 'Hosting')}</Link>}
              {isAdmin && <Link to="/admin" className={item}><ShieldCheck className="h-4 w-4" />{tr('Trang quản trị', 'Admin')}</Link>}
              <Link to="/profile" className={item}><User className="h-4 w-4" />{tr('Tài khoản', 'Account')}</Link>
              <button className={`${item} w-full text-left text-red-600`} onClick={async () => { await logout(); navigate('/') }}>
                <LogOut className="h-4 w-4" />{tr('Đăng xuất', 'Log out')}
              </button>
            </div>
          )}
        </div>
        </div>
      </div>
    </header>
  )
}

/** Nút chọn ngôn ngữ (VI / EN) và giao diện (Sáng → Tối → Theo hệ thống). */
function PrefButtons() {
  const { lang, setLang, theme, setTheme } = usePrefs()
  const order = ['light', 'dark', 'system']
  const next = order[(order.indexOf(theme) + 1) % order.length]
  const Icon = theme === 'light' ? Sun : theme === 'dark' ? Moon : Monitor
  const themeName = { light: tr('Sáng', 'Light'), dark: tr('Tối', 'Dark'), system: tr('Theo hệ thống', 'System') }
  const btn = 'flex h-9 items-center justify-center rounded-full border border-stone-300 bg-white text-xs font-bold text-stone-700 transition hover:border-stone-900 hover:shadow-sm'
  return (
    <>
      <button type="button" onClick={() => setLang(lang === 'vi' ? 'en' : 'vi')} className={`${btn} w-11`}
        title={lang === 'vi' ? 'Switch to English' : 'Chuyển sang tiếng Việt'} aria-label={lang === 'vi' ? 'Switch to English' : 'Chuyển sang tiếng Việt'}>
        {lang === 'vi' ? 'VI' : 'EN'}
      </button>
      <button type="button" onClick={() => setTheme(next)} className={`${btn} w-9`}
        title={`${tr('Giao diện', 'Theme')}: ${themeName[theme]} → ${themeName[next]}`} aria-label={`${tr('Giao diện', 'Theme')}: ${themeName[theme]}`}>
        <Icon className="h-4 w-4" />
      </button>
    </>
  )
}
