import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import api from '../api/client'
import { ExternalLink } from 'lucide-react'
import Navbar from './Navbar'
import { useAuth } from '../context/AuthContext'
import { tr } from '../i18n'

/** Bố cục trang quản lý: thanh bên trái + nội dung. items = [{to, label, icon, end}] */
export default function DashboardLayout({ title, items }) {
  const { user } = useAuth()
  const location = useLocation()
  const [badges, setBadges] = useState({})
  // Số việc cần xử lý cạnh từng mục menu; tự làm mới mỗi 30 giây và khi chuyển trang
  useEffect(() => {
    let alive = true
    const load = () => api.get('/notifications/badges/').then((r) => alive && setBadges(r.data)).catch(() => {})
    load()
    const t = setInterval(load, 30000)
    window.addEventListener('stayhub:refresh-badges', load)
    return () => { alive = false; clearInterval(t); window.removeEventListener('stayhub:refresh-badges', load) }
  }, [location.pathname])
  return (
    <div className="min-h-screen bg-[#f6f5f3]">
      <Navbar wide />
      <div className="mx-auto flex w-full max-w-[1760px] flex-col gap-6 px-4 py-6 sm:px-6 lg:flex-row lg:px-8 2xl:gap-8">
        <aside className="min-w-0 lg:w-64 lg:shrink-0 2xl:w-72">
          <div className="card sticky top-24 p-3">
            <div className="mb-3 flex items-center gap-3 rounded-xl bg-gradient-to-br from-stone-900 to-stone-700 p-4 text-white">
              <span className="flex h-11 w-11 items-center justify-center rounded-full bg-gradient-to-br from-brand-500 to-pink-600 font-bold">{user?.full_name?.split(' ').pop()?.[0]}</span>
              <div className="min-w-0"><p className="truncate font-semibold">{user?.full_name}</p><p className="text-xs uppercase tracking-wider text-white/60">{title}</p></div>
            </div>
            <nav className="no-scrollbar flex gap-1 overflow-x-auto lg:flex-col">
              {items.map(({ to, label, icon: Icon, end, badge }) => (
                <NavLink key={to} to={to} end={end}
                  className={({ isActive }) => `flex shrink-0 items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${isActive ? 'bg-brand-50 text-brand-700' : 'text-stone-600 hover:bg-stone-100 hover:text-stone-900'}`}>
                  <Icon className="h-[18px] w-[18px]" /><span className="flex-1">{label}</span>
                  {badge && badges[badge] > 0 && (
                    <span className="min-w-5 rounded-full bg-brand-600 px-1.5 py-0.5 text-center text-[11px] font-bold leading-none text-white" title={tr('Việc cần xử lý', 'Needs attention')}>{badges[badge] > 99 ? '99+' : badges[badge]}</span>
                  )}
                </NavLink>
              ))}
            </nav>
            <Link to="/" className="mt-3 hidden items-center gap-2 rounded-xl border border-dashed border-stone-300 px-3 py-2.5 text-sm text-stone-500 hover:border-stone-500 hover:text-stone-800 lg:flex"><ExternalLink className="h-4 w-4" />{tr('Xem trang khách', 'View guest site')}</Link>
          </div>
        </aside>
        <section className="min-w-0 flex-1 animate-fade-up"><Outlet /></section>
      </div>
    </div>
  )
}
