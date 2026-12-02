import { useEffect } from 'react'
import { createPortal } from 'react-dom'
import { LoaderCircle, Star } from 'lucide-react'
import { tr } from '../i18n'

export function Spinner({ className = 'h-6 w-6' }) {
  return <LoaderCircle className={`animate-spin text-brand-600 ${className}`} />
}

export function PageLoader() {
  return <div className="flex min-h-[40vh] items-center justify-center"><Spinner className="h-8 w-8" /></div>
}

export function Badge({ status, map }) {
  const s = map[status] || { label: status, cls: 'bg-stone-100 text-stone-700 ring-stone-200' }
  return <span className={`inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${s.cls}`}>{s.label}</span>
}

export function EmptyState({ icon: Icon, title, children }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-3xl border border-dashed border-stone-300 bg-white/60 px-6 py-16 text-center">
      {Icon && <Icon className="mb-3 h-10 w-10 text-stone-400" />}
      <p className="font-semibold text-stone-800">{title}</p>
      {children && <div className="mt-1 text-sm text-stone-500">{children}</div>}
    </div>
  )
}

export function Rating({ value, count, size = 'sm' }) {
  if (value == null) return <span className="text-sm text-stone-500">{tr('Chưa có đánh giá', 'No reviews yet')}</span>
  return (
    <span className={`inline-flex items-center gap-1 ${size === 'lg' ? 'text-base' : 'text-sm'}`}>
      <Star className="h-4 w-4 fill-gray-900 text-stone-900" />
      <span className="font-semibold">{Number(value).toFixed(2)}</span>
      {count != null && <span className="text-stone-500">({count} đánh giá)</span>}
    </span>
  )
}

export function StarInput({ value, onChange }) {
  return (
    <div className="flex gap-1">
      {[1, 2, 3, 4, 5].map((n) => (
        <button type="button" key={n} onClick={() => onChange(n)} aria-label={`${n} sao`}>
          <Star className={`h-7 w-7 ${n <= value ? 'fill-amber-400 text-amber-400' : 'text-stone-300'}`} />
        </button>
      ))}
    </div>
  )
}

export function Modal({ open, onClose, title, children, footer, wide }) {
  // Khóa cuộn trang nền + đóng bằng phím Esc khi hộp thoại mở
  useEffect(() => {
    if (!open) return
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const esc = (e) => e.key === 'Escape' && onClose?.()
    document.addEventListener('keydown', esc)
    return () => { document.body.style.overflow = prev; document.removeEventListener('keydown', esc) }
  }, [open, onClose])
  if (!open) return null
  // Render ra thẳng <body> (portal): tránh bị kẹt dưới thanh điều hướng khi phần tử cha có transform/animation
  return createPortal(
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-stone-950/50 p-4 backdrop-blur-sm" onClick={onClose} role="dialog" aria-modal="true" aria-label={typeof title === 'string' ? title : undefined}>
      <div className={`flex w-full ${wide ? 'max-w-2xl' : 'max-w-md'} max-h-[90dvh] animate-fade-up flex-col overflow-hidden rounded-3xl bg-white shadow-2xl`} onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between gap-3 border-b border-stone-100 px-6 py-4">
          <span className="min-w-0 text-lg font-bold">{title}</span>
          <button onClick={onClose} className="shrink-0 rounded-full p-1.5 text-stone-500 hover:bg-stone-100" aria-label={tr('Đóng', 'Close')}>✕</button>
        </div>
        <div className="overflow-auto px-6 py-5">{children}</div>
        {footer && <div className="flex flex-wrap justify-between gap-2 border-t border-stone-100 px-6 py-4 [&>*:only-child]:ml-auto">{footer}</div>}
      </div>
    </div>,
    document.body,
  )
}

export function Pagination({ page, count, pageSize = 12, onChange }) {
  const pages = Math.ceil((count || 0) / pageSize)
  if (pages <= 1) return null
  return (
    <div className="mt-8 flex items-center justify-center gap-1">
      {Array.from({ length: pages }, (_, i) => i + 1).map((p) => (
        <button key={p} onClick={() => onChange(p)}
          className={`h-9 w-9 rounded-full text-sm font-medium ${p === page ? 'bg-stone-900 text-white shadow' : 'hover:bg-stone-200/60'}`}>{p}</button>
      ))}
    </div>
  )
}

export function StatCard({ icon: Icon, label, value, hint }) {
  return (
    <div className="card relative overflow-hidden p-5 transition hover:-translate-y-0.5 hover:shadow-[var(--shadow-lift)]">
      <div className="absolute -right-6 -top-6 h-24 w-24 rounded-full bg-brand-100/60" />
      <div className="relative flex items-center justify-between">
        <span className="text-sm font-medium text-stone-500">{label}</span>
        {Icon && <span className="rounded-xl bg-gradient-to-br from-brand-500 to-pink-600 p-2.5 text-white shadow-md shadow-brand-600/30"><Icon className="h-4 w-4" /></span>}
      </div>
      <div className="relative mt-3 whitespace-nowrap text-[22px] font-extrabold tracking-tight text-stone-900">{value}</div>
      {hint && <div className="relative mt-1 text-xs text-stone-500">{hint}</div>}
    </div>
  )
}
