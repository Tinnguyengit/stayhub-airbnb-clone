import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Bell, BedDouble, CheckCheck, CircleX, DoorOpen, Wallet } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import { vi } from 'date-fns/locale'
import { notificationApi } from '../api/services'
import { tr } from '../i18n'

const ICON = { new_booking: BedDouble, payment: Wallet, assigned: DoorOpen, cancelled: CircleX }

/** Chuông thông báo trên thanh điều hướng – tự làm mới mỗi 20 giây. */
export default function NotificationBell() {
  const [count, setCount] = useState(0)
  const [items, setItems] = useState(null)
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  const navigate = useNavigate()

  const refresh = useCallback(() => notificationApi.unread().then((r) => setCount(r.count)).catch(() => {}), [])
  useEffect(() => {
    refresh()
    const t = setInterval(refresh, 20000)
    return () => clearInterval(t)
  }, [refresh])
  useEffect(() => {
    const close = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false)
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [])

  const toggle = () => {
    if (!open) notificationApi.list({ page_size: 8 }).then((d) => setItems(d.results))
    setOpen(!open)
  }
  const go = async (n) => {
    if (!n.is_read) { await notificationApi.read(n.id); refresh() }
    setOpen(false)
    if (n.link) navigate(n.link === '/trips' ? '/my-bookings' : n.link)
  }
  const readAll = async () => {
    await notificationApi.readAll()
    setItems((xs) => xs?.map((x) => ({ ...x, is_read: true })))
    setCount(0)
  }

  return (
    <div className="relative" ref={ref}>
      <button onClick={toggle} aria-label={tr('Thông báo', 'Notifications')} className="relative flex h-10 w-10 items-center justify-center rounded-full border border-stone-300 bg-white transition hover:shadow-md">
        <Bell className="h-[18px] w-[18px]" />
        {count > 0 && <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-brand-600 px-1 text-[11px] font-bold text-white ring-2 ring-white">{count > 9 ? '9+' : count}</span>}
      </button>
      {open && (
        <div className="absolute right-0 mt-2 w-[22rem] max-w-[calc(100vw-2rem)] overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-[var(--shadow-lift)]">
          <div className="flex items-center justify-between border-b border-stone-100 px-4 py-3">
            <span className="font-semibold">{tr('Thông báo', 'Notifications')}</span>
            {count > 0 && <button className="flex items-center gap-1 text-xs font-medium text-brand-600" onClick={readAll}><CheckCheck className="h-4 w-4" />{tr('Đánh dấu đã đọc', 'Mark all read')}</button>}
          </div>
          <div className="max-h-96 overflow-auto">
            {!items ? <p className="p-4 text-sm text-stone-500">{tr('Đang tải...', 'Loading...')}</p> : !items.length ? <p className="p-4 text-sm text-stone-500">{tr('Chưa có thông báo nào.', 'No notifications yet.')}</p> : items.map((n) => {
              const Icon = ICON[n.kind] || Bell
              return (
                <button key={n.id} onClick={() => go(n)} className={`flex w-full gap-3 border-b border-stone-50 px-4 py-3 text-left transition hover:bg-stone-50 ${n.is_read ? '' : 'bg-brand-50/40'}`}>
                  <span className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${n.is_read ? 'bg-stone-100 text-stone-500' : 'bg-brand-100 text-brand-700'}`}><Icon className="h-4 w-4" /></span>
                  <span className="min-w-0">
                    <span className={`block text-sm ${n.is_read ? 'text-stone-700' : 'font-semibold text-stone-900'}`}>{n.title}</span>
                    {n.message && <span className="mt-0.5 line-clamp-2 block text-xs text-stone-500">{n.message}</span>}
                    <span className="mt-1 block text-[11px] text-stone-400">{formatDistanceToNow(new Date(n.created_at), { addSuffix: true, locale: vi })}</span>
                  </span>
                </button>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
