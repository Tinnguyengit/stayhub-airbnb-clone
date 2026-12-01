import { useEffect, useMemo, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { parseISO } from 'date-fns'
import DateRangePopover from './DateRangePopover'
import toast from 'react-hot-toast'
import { Baby, Banknote, CreditCard, Minus, PawPrint, Plus, QrCode } from 'lucide-react'
import { bookingApi, paymentApi, roomApi } from '../api/services'
import { errorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { PAYMENT_METHODS, formatDate, formatVND, toISO } from '../utils/format'
import { Spinner } from './ui'

const METHOD_ICON = { vnpay: CreditCard, bank: QrCode, cash: Banknote }

export default function BookingWidget({ room, initial, categoryId, onCategory, onSummary, className = 'card sticky top-24 rounded-3xl p-6 shadow-[var(--shadow-lift)]' }) {
  const { user, isGuest } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [range, setRange] = useState(() =>
    initial.check_in && initial.check_out ? { from: parseISO(initial.check_in), to: parseISO(initial.check_out) } : undefined)
  const [adults, setAdults] = useState(Math.max(1, Number(initial.guests) - Number(initial.children || 0)) || 1)
  const [children, setChildren] = useState(room.allow_children ? Number(initial.children) || 0 : 0)
  const [pets, setPets] = useState(room.allow_pets && initial.pets === 'true')
  const [method, setMethod] = useState(room.payment_methods[0])
  const [note, setNote] = useState('')
  const [unavailable, setUnavailable] = useState([])
  const [avail, setAvail] = useState(null)
  const [loading, setLoading] = useState(false)
  const [showGuests, setShowGuests] = useState(false)
  const guestRef = useRef(null)

  useEffect(() => { roomApi.unavailable(room.id).then(setUnavailable) }, [room.id])
  useEffect(() => {
    const close = (e) => guestRef.current && !guestRef.current.contains(e.target) && setShowGuests(false)
    document.addEventListener('click', close)
    return () => document.removeEventListener('click', close)
  }, [])

  const blocked = useMemo(() => unavailable.map((r) => ({ from: parseISO(r.start), to: parseISO(r.end) })), [unavailable])

  // Số phòng còn trống của từng loại phòng trong khoảng ngày đã chọn
  useEffect(() => {
    setAvail(null)
    if (!range?.from || !range?.to) return
    roomApi.availability(room.id, toISO(range.from), toISO(range.to))
      .then(setAvail).catch((e) => toast.error(errorMessage(e)))
  }, [range, room.id])

  const cat = room.categories.find((c) => c.id === categoryId) || room.categories[0]
  const catAvail = avail?.find((a) => a.category_id === cat?.id)
  const total = adults + children
  const tooMany = cat && total > cat.max_guests
  const nights = range?.from && range?.to ? Math.round((range.to - range.from) / 86400000) : 0
  const subtotal = cat ? cat.price_per_night * nights : 0
  const service = Math.round(subtotal * 0.05)
  const grand = subtotal + Number(room.cleaning_fee) + service

  const submit = async () => {
    if (!user) return navigate('/login', { state: { from: location } })
    if (!isGuest) return toast.error('Chỉ tài khoản khách thuê mới được đặt phòng.')
    setLoading(true)
    try {
      const b = await bookingApi.create({
        room_id: room.id, category_id: cat.id, check_in: toISO(range.from), check_out: toISO(range.to),
        adults, children, has_pets: pets, payment_method: method, note,
      })
      if (method === 'vnpay') {
        toast.success('Đã giữ chỗ! Đang chuyển sang VNPay...')
        const { payment_url } = await paymentApi.create(b.id, '')
        window.location.href = payment_url
        return
      }
      if (method === 'bank') return navigate(`/pay/bank/${b.id}`)
      toast.success('Đặt phòng thành công! Bạn thanh toán khi đến nơi.')
      navigate(`/my-bookings?highlight=${b.id}`)
    } catch (e) {
      toast.error(errorMessage(e))
    } finally { setLoading(false) }
  }

  useEffect(() => { onSummary?.({ range, nights, grand, catName: cat?.name }) }, [range, nights, grand, cat?.name]) // eslint-disable-line
  const canBook = cat && nights > 0 && catAvail?.free_units > 0 && !tooMany && method
  return (
    <div className={className}>
      <p><span className="text-2xl font-extrabold">{formatVND(cat?.price_per_night ?? room.price_per_night)}</span> <span className="text-stone-500">/ đêm</span></p>

      <div className="mt-4 rounded-2xl border border-stone-300">
        <DateRangePopover value={range} onChange={setRange} blocked={blocked} months={1} popoverClass="-inset-x-3"
          renderTrigger={({ openAt, from, to, active }) => (
            <div className="grid grid-cols-2 text-left">
              {[['from', 'Nhận phòng', from], ['to', 'Trả phòng', to]].map(([k, label, d]) => (
                <button key={k} type="button" data-testid={`date-${k}`} onClick={() => openAt(k)}
                  className={`p-3 text-left ${k === 'from' ? 'rounded-tl-2xl border-r border-stone-300' : 'rounded-tr-2xl'} ${active === k ? 'ring-2 ring-inset ring-stone-900' : ''}`}>
                  <p className="text-[10px] font-bold uppercase">{label}</p>
                  <p className={`text-sm ${d ? '' : 'text-stone-400'}`}>{d ? formatDate(d) : 'Chọn ngày'}</p>
                </button>
              ))}
            </div>
          )} />
        <div className="border-t border-stone-300 p-3">
          <p className="text-[10px] font-bold uppercase">Loại phòng</p>
          <select className="w-full bg-transparent text-sm outline-none" value={cat?.id} onChange={(e) => onCategory(Number(e.target.value))}>
            {room.categories.map((c) => {
              const a = avail?.find((x) => x.category_id === c.id)
              return <option key={c.id} value={c.id}>{c.name} · {formatVND(c.price_per_night)}{a ? (a.free_units ? ` · còn ${a.free_units} phòng` : ' · hết phòng') : ''}</option>
            })}
          </select>
        </div>
        <div className="relative border-t border-stone-300" ref={guestRef}>
          <button type="button" className="w-full p-3 text-left" onClick={() => setShowGuests(!showGuests)}>
            <p className="text-[10px] font-bold uppercase">Khách</p>
            <p className="text-sm">{adults} người lớn{children ? `, ${children} trẻ em` : ''}{pets ? ', thú cưng' : ''}</p>
          </button>
          {showGuests && (
            <div className="absolute inset-x-0 top-full z-20 mt-1 space-y-4 rounded-2xl border border-stone-200 bg-white p-4 shadow-[var(--shadow-lift)]">
              <Counter label="Người lớn" hint="Từ 17 tuổi trở lên" value={adults} min={1} max={cat?.max_guests || 16} onChange={setAdults} />
              <Counter label="Trẻ em" hint={room.allow_children ? 'Dưới 17 tuổi' : 'Chỗ nghỉ không nhận trẻ em'} icon={Baby}
                value={children} min={0} max={room.allow_children ? 10 : 0} onChange={setChildren} />
              <label className={`flex items-center justify-between ${room.allow_pets ? '' : 'opacity-50'}`}>
                <span><span className="flex items-center gap-1.5 font-medium"><PawPrint className="h-4 w-4" />Mang theo thú cưng</span>
                  <span className="text-xs text-stone-500">{room.allow_pets ? 'Chủ nhà cho phép' : 'Chỗ nghỉ không cho phép thú cưng'}</span></span>
                <input type="checkbox" className="h-5 w-5 accent-brand-600" disabled={!room.allow_pets} checked={pets} onChange={(e) => setPets(e.target.checked)} />
              </label>
            </div>
          )}
        </div>
      </div>
      {tooMany && <p className="mt-2 rounded-lg bg-amber-50 p-2 text-sm text-amber-800">“{cat.name}” tối đa {cat.max_guests} khách – hãy chọn loại phòng lớn hơn.</p>}

      <div className="mt-4">
        <p className="mb-2 text-sm font-semibold">Phương thức thanh toán</p>
        {!room.payment_methods.length && <p className="rounded-lg bg-amber-50 p-2 text-sm text-amber-800">Chủ nhà chưa thiết lập tài khoản nhận chuyển khoản nên chưa nhận đặt phòng trực tuyến.</p>}
        <div className="space-y-2">
          {room.payment_methods.map((m) => {
            const Icon = METHOD_ICON[m]
            return (
              <label key={m} className={`flex cursor-pointer items-center gap-3 rounded-xl border px-3 py-2.5 text-sm transition ${method === m ? 'border-stone-900 bg-stone-50' : 'border-stone-200 hover:border-stone-400'}`}>
                <input type="radio" name="method" className="accent-brand-600" checked={method === m} onChange={() => setMethod(m)} />
                <Icon className="h-4 w-4 shrink-0 text-stone-600" />
                <span><span className="font-medium">{PAYMENT_METHODS[m].label}</span><span className="block text-xs text-stone-500">{PAYMENT_METHODS[m].desc}</span></span>
              </label>
            )
          })}
        </div>
      </div>
      <textarea className="input mt-3" rows={2} placeholder="Lời nhắn cho chủ nhà (không bắt buộc)" value={note} onChange={(e) => setNote(e.target.value)} />

      {nights > 0 && cat && (
        <div className="mt-4 space-y-2 text-sm">
          {catAvail && !catAvail.free_units && <p className="rounded-lg bg-red-50 p-2 text-red-700">“{cat.name}” đã hết phòng trong khoảng ngày này.</p>}
          <Row label={`${formatVND(cat.price_per_night)} × ${nights} đêm`} value={formatVND(subtotal)} />
          <Row label="Phí dọn dẹp" value={formatVND(room.cleaning_fee)} />
          <Row label="Phí dịch vụ (5%)" value={formatVND(service)} />
          <div className="border-t border-stone-200 pt-2"><Row label={<b>Tổng cộng</b>} value={<b>{formatVND(grand)}</b>} /></div>
        </div>
      )}
      <div className="max-lg:sticky max-lg:bottom-0 max-lg:-mx-5 max-lg:border-t max-lg:border-stone-100 max-lg:bg-white max-lg:px-5 max-lg:pb-3">
      <button className="btn-primary mt-4 w-full rounded-xl py-3.5 text-base" disabled={!canBook || loading} onClick={submit}>
        {loading && <Spinner className="h-4 w-4 text-white" />}
        {!nights ? 'Chọn ngày để đặt phòng' : method === 'cash' ? 'Đặt phòng' : 'Đặt phòng & thanh toán'}
      </button>
      <p className="mt-2 text-center text-xs text-stone-500">
        {method === 'cash' ? 'Không cần trả trước – thanh toán trực tiếp khi nhận phòng.' : 'Phòng được giữ 30 phút để bạn hoàn tất thanh toán.'}
      </p>
      </div>
    </div>
  )
}

function Counter({ label, hint, value, min, max, onChange, icon: Icon }) {
  return (
    <div className="flex items-center justify-between">
      <span><span className="flex items-center gap-1.5 font-medium">{Icon && <Icon className="h-4 w-4" />}{label}</span><span className="text-xs text-stone-500">{hint}</span></span>
      <span className="flex items-center gap-3">
        <button type="button" aria-label={`Giảm ${label}`} className="flex h-8 w-8 items-center justify-center rounded-full border border-stone-300 disabled:opacity-30" disabled={value <= min} onClick={() => onChange(value - 1)}><Minus className="h-4 w-4" /></button>
        <span className="w-4 text-center">{value}</span>
        <button type="button" aria-label={`Tăng ${label}`} className="flex h-8 w-8 items-center justify-center rounded-full border border-stone-300 disabled:opacity-30" disabled={value >= max} onClick={() => onChange(value + 1)}><Plus className="h-4 w-4" /></button>
      </span>
    </div>
  )
}

function Row({ label, value }) {
  return <div className="flex justify-between"><span className="text-stone-600">{label}</span><span>{value}</span></div>
}
