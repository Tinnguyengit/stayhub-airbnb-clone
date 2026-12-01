import { useEffect, useMemo, useRef, useState } from 'react'
import { DayPicker } from 'react-day-picker'
import { enUS, vi } from 'react-day-picker/locale'
import 'react-day-picker/style.css'
import { addDays, differenceInCalendarDays, isBefore, isSameDay, startOfToday } from 'date-fns'
import { X } from 'lucide-react'
import { formatDate } from '../utils/format'
import { getLang, tr } from '../i18n'

/** true khi màn hình đủ rộng để hiện 2 tháng cạnh nhau */
function useWide(query = '(min-width: 768px)') {
  const [wide, setWide] = useState(() => typeof window !== 'undefined' && window.matchMedia(query).matches)
  useEffect(() => {
    const m = window.matchMedia(query)
    const fn = () => setWide(m.matches)
    m.addEventListener('change', fn)
    return () => m.removeEventListener('change', fn)
  }, [query])
  return wide
}

/**
 * Ô chọn ngày nhận/trả phòng: bấm vào thì lịch nổi lên ngay bên dưới, giữ mở cho đến khi
 * chọn xong cả ngày đến và ngày đi (hoặc bấm ra ngoài / nút đóng).
 *  - value: { from?: Date, to?: Date }
 *  - blocked: [{ from: Date, to: Date }] các đêm đã kín (bao gồm cả hai đầu)
 *  - renderTrigger({ open, openAt, from, to, active }) vẽ hai ô ngày
 *  - popoverClass: vị trí/kích thước của khung lịch
 */
export default function DateRangePopover({ value, onChange, blocked = [], renderTrigger, popoverClass = 'left-0', className = '', months }) {
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState('from')
  const ref = useRef(null)
  const wide = useWide()
  const from = value?.from
  const to = value?.to
  const today = startOfToday()

  useEffect(() => {
    if (!open) return
    const close = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false)
    const esc = (e) => e.key === 'Escape' && setOpen(false)
    document.addEventListener('click', close)
    document.addEventListener('keydown', esc)
    return () => { document.removeEventListener('click', close); document.removeEventListener('keydown', esc) }
  }, [open])

  // Đêm kín đầu tiên sau ngày nhận phòng: ngày đó vẫn được chọn làm ngày trả phòng,
  // nhưng mọi ngày sau nó thì không (không được ở xuyên qua đêm đã kín).
  const firstBlockedAfter = useMemo(() => {
    if (!from || to) return null
    const starts = blocked.map((b) => b.from).filter((d) => !isBefore(d, from) && !isSameDay(d, from)).sort((a, b) => a - b)
    return starts[0] || null
  }, [blocked, from, to])

  const disabled = useMemo(() => {
    const list = [{ before: today }]
    if (from && !to && active === 'to') {
      if (firstBlockedAfter) list.push({ after: firstBlockedAfter })
      blocked.forEach((b) => {
        if (firstBlockedAfter && isSameDay(b.from, firstBlockedAfter)) return
        list.push({ from: b.from, to: b.to })
      })
    } else {
      blocked.forEach((b) => list.push({ from: b.from, to: b.to }))
    }
    return list
  }, [blocked, from, to, active, firstBlockedAfter, today])

  const isBlockedNight = (d) => blocked.some((b) => d >= b.from && d <= b.to)

  const pick = (day) => {
    if (!day) return
    if (active === 'from' || !from || to || !isBefore(from, day)) {
      if (isBlockedNight(day)) return
      onChange({ from: day, to: undefined })
      setActive('to')
      return
    }
    onChange({ from, to: day })
    setActive('from')
    setOpen(false)
  }

  const openAt = (which) => {
    setActive(which === 'to' && from ? 'to' : 'from')
    setOpen(true)
  }
  const nights = from && to ? differenceInCalendarDays(to, from) : 0
  const n = months ?? (wide ? 2 : 1)

  return (
    <div ref={ref} className={`relative ${className}`}>
      {renderTrigger({ open, openAt, from, to, active: open ? active : null })}
      {open && (
        <div className={`absolute top-full z-50 mt-2 rounded-3xl border border-stone-200 bg-white p-4 shadow-[var(--shadow-lift)] animate-fade-up ${popoverClass}`}
          role="dialog" aria-label={tr('Chọn ngày', 'Select date')}>
          <div className="mb-1 flex items-start justify-between gap-3 px-1">
            <div>
              <p className="font-semibold text-stone-900">{active === 'to' && from ? tr('Chọn ngày trả phòng', 'Select check-out date') : tr('Chọn ngày nhận phòng', 'Select check-in date')}</p>
              <p className="text-xs text-stone-500">
                {nights ? tr(`${formatDate(from)} → ${formatDate(to)} · ${nights} đêm`, `${formatDate(from)} → ${formatDate(to)} · ${nights} nights`)
                  : from ? tr(`Nhận phòng ${formatDate(from)} – chọn tiếp ngày trả phòng`, `Check-in ${formatDate(from)} – now pick check-out`) : tr('Ngày gạch ngang là ngày đã kín', 'Crossed-out dates are fully booked')}
              </p>
            </div>
            <button type="button" aria-label={tr('Đóng lịch', 'Close calendar')} onClick={() => setOpen(false)} className="rounded-full p-1.5 text-stone-500 hover:bg-stone-100"><X className="h-4 w-4" /></button>
          </div>
          <div className="flex justify-center">
            <DayPicker mode="range" locale={getLang() === 'en' ? enUS : vi} numberOfMonths={n} pagedNavigation
              selected={from ? { from, to } : undefined}
              onSelect={(_, day) => pick(day)}
              defaultMonth={from || today}
              disabled={disabled} startMonth={today} endMonth={addDays(today, 365)} />
          </div>
          <div className="mt-2 flex items-center justify-between border-t border-stone-100 px-1 pt-3">
            <button type="button" className="text-sm font-semibold text-stone-700 underline underline-offset-2 disabled:opacity-40"
              disabled={!from} onClick={() => { onChange(undefined); setActive('from') }}>{tr('Xóa ngày', 'Clear dates')}</button>
            <button type="button" className="btn-dark rounded-xl px-5 py-2" onClick={() => setOpen(false)}>{tr('Đóng', 'Close')}</button>
          </div>
        </div>
      )}
    </div>
  )
}
