import { useState } from 'react'
import { BedDouble, CalendarRange, Check, ChevronLeft, ChevronRight, CigaretteOff, Cigarette, Eye, Ruler, ShowerHead, User, Users } from 'lucide-react'
import { formatDate } from '../utils/format'
import { Modal } from './ui'
import { formatVND } from '../utils/format'
import { tr } from '../i18n'

const Chip = ({ icon: Icon, children }) => (
  <span className="inline-flex items-center gap-1.5 rounded-lg border border-stone-200 px-2.5 py-1 text-xs text-stone-700"><Icon className="h-3.5 w-3.5" />{children}</span>
)

const CheckList = ({ items }) => (
  <ul className="grid gap-x-6 gap-y-1.5 text-sm text-stone-700 sm:grid-cols-2">
    {items.map((x) => <li key={x} className="flex items-start gap-2"><Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />{x}</li>)}
  </ul>
)

/** Các điểm nổi bật ngắn của loại phòng (diện tích, hướng nhìn, vài tiện nghi). */
export function CategoryHighlights({ c, max = 4 }) {
  const top = [...(c.room_amenities || []), ...(c.bathroom_items || [])].slice(0, max)
  return (
    <span className="flex flex-wrap gap-1.5">
      {c.area && <Chip icon={Ruler}>{c.area} m²</Chip>}
      {c.view && <Chip icon={Eye}>{c.view}</Chip>}
      {top.map((x) => <Chip key={x} icon={Check}>{x}</Chip>)}
    </span>
  )
}

/** Ảnh của loại phòng: ảnh lớn + dải ảnh nhỏ, vuốt / bấm mũi tên để chuyển. */
function Gallery({ images }) {
  const [i, setI] = useState(0)
  if (!images.length) return null
  const go = (d) => setI((i + d + images.length) % images.length)
  return (
    <div data-testid="category-gallery">
      <div className="relative aspect-[16/10] overflow-hidden rounded-2xl bg-stone-100">
        <img src={images[i]} alt="" className="h-full w-full object-cover" />
        {images.length > 1 && <>
          <button type="button" onClick={() => go(-1)} aria-label={tr('Ảnh trước', 'Previous')} className="absolute left-2 top-1/2 -translate-y-1/2 rounded-full bg-white/90 p-1.5 shadow"><ChevronLeft className="h-4 w-4" /></button>
          <button type="button" onClick={() => go(1)} aria-label={tr('Ảnh sau', 'Next')} className="absolute right-2 top-1/2 -translate-y-1/2 rounded-full bg-white/90 p-1.5 shadow"><ChevronRight className="h-4 w-4" /></button>
          <span className="absolute bottom-2 right-2 rounded-full bg-black/60 px-2 py-0.5 text-xs text-white">{i + 1}/{images.length}</span>
        </>}
      </div>
      {images.length > 1 && (
        <div className="no-scrollbar mt-2 flex gap-2 overflow-x-auto">
          {images.map((src, k) => (
            <button type="button" key={k} onClick={() => setI(k)} className={`h-14 w-20 shrink-0 overflow-hidden rounded-lg ring-2 ${k === i ? 'ring-stone-900' : 'ring-transparent opacity-70'}`}>
              <img src={src} alt="" className="h-full w-full object-cover" /></button>
          ))}
        </div>
      )}
    </div>
  )
}

/** Bảng giá theo số khách / phòng (giá chuẩn, chưa gồm điều chỉnh cuối tuần – lễ). */
function PriceTable({ c, rules }) {
  const max = Math.min(c.max_guests || 1, 8)
  const base = Number(c.price_per_night)
  const rows = Array.from({ length: max }, (_, i) => i + 1).map((n) => {
    const p = Number(c.occupancy_prices?.[n]) || base
    const extra = Math.round(p * Number(c.tax_rate || 0) / 100) + Number(c.extra_fee || 0)
    return { n, p, extra }
  })
  const distinct = new Set(rows.map((r) => r.p)).size > 1
  const mine = (rules || []).filter((r) => !r.category || r.category === c.id)
  return (
    <div className="overflow-hidden rounded-2xl border border-stone-200" data-testid="price-table">
      <table className="w-full text-sm">
        <thead className="bg-stone-50 text-left text-xs font-semibold uppercase tracking-wide text-stone-500">
          <tr><th className="p-3">{tr('Số khách', 'Guests')}</th><th className="p-3">{tr('Giá / đêm', 'Price / night')}</th><th className="hidden p-3 sm:table-cell">{tr('Thuế & phí', 'Taxes & fees')}</th></tr>
        </thead>
        <tbody>
          {(distinct ? rows : rows.slice(-1)).map((r) => (
            <tr key={r.n} className="border-t border-stone-100">
              <td className="p-3"><span className="flex items-center gap-0.5" title={`${r.n}`}>{Array.from({ length: r.n }, (_, k) => <User key={k} className="h-4 w-4 fill-stone-800 text-stone-800" />)}
                {!distinct && <span className="ml-1 text-xs text-stone-500">{tr(`tối đa ${r.n}`, `up to ${r.n}`)}</span>}</span></td>
              <td className="p-3"><b>{formatVND(r.p)}</b>{r.p < base && <span className="ml-2 rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700">-{Math.round((1 - r.p / base) * 100)}%</span>}
                <span className="block text-xs text-stone-500 sm:hidden">{r.extra > 0 ? `+ ${formatVND(r.extra)} ${tr('thuế & phí', 'taxes & fees')}` : tr('Đã gồm thuế & phí', 'Taxes & fees included')}</span></td>
              <td className="hidden p-3 text-xs text-stone-500 sm:table-cell">{r.extra > 0 ? `+ ${formatVND(r.extra)}` : tr('Không có', 'None')}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {(Number(c.weekend_rate) > 0 || mine.length > 0) && (
        <div className="space-y-1 border-t border-stone-100 bg-amber-50/50 p-3 text-xs text-stone-600">
          {Number(c.weekend_rate) > 0 && <p>{tr(`Đêm thứ Sáu, thứ Bảy: +${Number(c.weekend_rate)}%`, `Friday & Saturday nights: +${Number(c.weekend_rate)}%`)}</p>}
          {mine.slice(0, 5).map((r) => (
            <p key={r.name + r.start_date} className="flex items-center gap-1"><CalendarRange className="h-3.5 w-3.5" />{r.name} ({formatDate(r.start_date)} → {formatDate(r.end_date)}): {r.adjust_percent > 0 ? '+' : ''}{r.adjust_percent}%</p>
          ))}
          <p className="text-stone-400">{tr('Giá chính xác theo từng đêm hiện ở khung đặt phòng khi chọn ngày.', 'Exact nightly prices show in the booking box once you pick dates.')}</p>
        </div>
      )}
    </div>
  )
}

/** Hộp thoại chi tiết loại phòng: mô tả, phòng tắm, hướng nhìn, tiện nghi, hút thuốc, giá – thuế – phí. */
export default function CategoryDetail({ c, onClose, onPick, fallbackImages = [], rules = [] }) {
  if (!c) return null
  const photos = c.images?.length ? c.images.map((x) => x.image) : fallbackImages
  const bath = c.bathroom_items || []
  const amen = c.room_amenities || []
  return (
    <Modal open onClose={onClose} title={c.name} wide
      footer={<div className="flex w-full flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-stone-600"><b className="text-lg text-stone-900">{formatVND(c.price_per_night)}</b> {tr('/ đêm', '/ night')}
          {(Number(c.tax_rate) > 0 || Number(c.extra_fee) > 0) && <span className="block text-xs">+ {Number(c.tax_rate) > 0 && tr(`thuế ${Number(c.tax_rate)}%`, `${Number(c.tax_rate)}% tax`)}{Number(c.tax_rate) > 0 && Number(c.extra_fee) > 0 && ', '}{Number(c.extra_fee) > 0 && tr(`phí ${formatVND(c.extra_fee)}/đêm`, `${formatVND(c.extra_fee)}/night fee`)}</span>}</p>
        <button type="button" className="btn-primary" onClick={() => { onPick?.(c); onClose() }}>{tr('Chọn loại phòng này', 'Choose this room')}</button>
      </div>}>
      <div className="space-y-5" data-testid="category-detail">
        <Gallery key={c.id} images={photos} />
        <CategoryHighlights c={c} max={8} />
        <div className="space-y-1 text-sm text-stone-700">
          {c.area && <p><b>{tr('Kích thước phòng', 'Room size')}</b> {c.area} m²</p>}
          {c.beds && <p className="flex items-center gap-1.5"><BedDouble className="h-4 w-4" />{c.beds}</p>}
          <p className="flex items-center gap-1.5"><Users className="h-4 w-4" />{tr(`Tối đa ${c.max_guests} khách`, `Up to ${c.max_guests} guests`)}</p>
        </div>
        {c.description && <p className="whitespace-pre-line text-sm leading-relaxed text-stone-700">{c.description}</p>}
        <PriceTable c={c} rules={rules} />
        {bath.length > 0 && <div><h4 className="mb-2 flex items-center gap-1.5 font-semibold"><ShowerHead className="h-4 w-4" />{tr('Trong phòng tắm riêng của bạn:', 'In your private bathroom:')}</h4><CheckList items={bath} /></div>}
        {c.view && <div><h4 className="mb-2 font-semibold">{tr('Hướng tầm nhìn:', 'View:')}</h4><CheckList items={[c.view]} /></div>}
        {amen.length > 0 && <div><h4 className="mb-2 font-semibold">{tr('Tiện nghi:', 'Amenities:')}</h4><CheckList items={amen} /></div>}
        <p className="flex items-center gap-1.5 text-sm"><b>{tr('Hút thuốc:', 'Smoking:')}</b>
          {c.smoking_allowed ? <><Cigarette className="h-4 w-4" />{tr('Được hút thuốc', 'Smoking allowed')}</> : <><CigaretteOff className="h-4 w-4" />{tr('Không hút thuốc', 'No smoking')}</>}</p>
      </div>
    </Modal>
  )
}
