import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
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
import { tr } from '../i18n'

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
  const [rooms, setRooms] = useState(Math.max(1, Math.min(Number(initial.rooms) || 1, 10)))
  const [method, setMethod] = useState(room.payment_methods[0])
  const [note, setNote] = useState('')
  const [unavailable, setUnavailable] = useState([])
  const [avail, setAvail] = useState(null)
  const [loading, setLoading] = useState(false)
  const [showGuests, setShowGuests] = useState(false)
  const guestRef = useRef(null)
  // Khung đặt phòng dính (sticky) cao hơn màn hình laptop: cho nó cuộn theo trang đến khi thấy đáy
  // (nút đặt phòng) rồi mới dính lại – top = min(6rem, chiều cao cửa sổ − chiều cao khung − 16px)
  const boxRef = useRef(null)
  const [stickTop, setStickTop] = useState(96)
  useLayoutEffect(() => {
    const el = boxRef.current
    if (!el) return
    const fit = () => setStickTop(Math.min(96, window.innerHeight - el.offsetHeight - 16))
    fit()
    const ro = new ResizeObserver(fit); ro.observe(el)
    window.addEventListener('resize', fit)
    return () => { ro.disconnect(); window.removeEventListener('resize', fit) }
  }, [])

  useEffect(() => { roomApi.unavailable(room.id).then(setUnavailable) }, [room.id])
  useEffect(() => {
    const close = (e) => guestRef.current && !guestRef.current.contains(e.target) && setShowGuests(false)
    document.addEventListener('click', close)
    return () => document.removeEventListener('click', close)
  }, [])

  const blocked = useMemo(() => unavailable.map((r) => ({ from: parseISO(r.start), to: parseISO(r.end) })), [unavailable])

  // Số phòng còn trống của từng loại phòng trong khoảng ngày đã chọn
  // (kèm báo giá theo từng đêm: cuối tuần, mùa / lễ – tết, giá theo số khách / phòng)
  useEffect(() => { setAvail(null) }, [range, room.id])
  const guestCount = adults + children
  useEffect(() => {
    if (!range?.from || !range?.to) return
    let alive = true
    roomApi.availability(room.id, toISO(range.from), toISO(range.to), rooms, guestCount)
      .then((d) => alive && setAvail(d)).catch((e) => toast.error(errorMessage(e)))
    return () => { alive = false }
  }, [range, room.id, rooms, guestCount])

  const cat = room.categories.find((c) => c.id === categoryId) || room.categories[0]
  const catAvail = avail?.find((a) => a.category_id === cat?.id)
  const total = adults + children
  // Số phòng tối đa có thể đặt: số phòng còn trống (khi đã chọn ngày) hoặc số phòng của loại phòng
  const maxRooms = Math.max(1, Math.min(10, catAvail ? catAvail.free_units : (cat?.unit_count || 1)))
  useEffect(() => { if (rooms > maxRooms && (!catAvail || catAvail.free_units > 0)) setRooms(maxRooms) }, [maxRooms]) // eslint-disable-line
  const capacity = cat ? cat.max_guests * rooms : 0
  const tooMany = cat && total > capacity
  const nights = range?.from && range?.to ? Math.round((range.to - range.from) / 86400000) : 0
  // Số liệu lấy từ báo giá máy chủ (giá từng đêm); chưa có báo giá thì tạm tính theo giá chuẩn
  const q = catAvail && catAvail.nights === nights ? catAvail : null
  const avgPrice = q ? q.avg_price : Number(cat?.price_per_night || 0)
  const subtotal = q ? q.subtotal : avgPrice * nights * rooms
  const service = q ? q.service_fee : Math.round(subtotal * 0.05)
  const cleaning = q ? q.cleaning_fee : Number(room.cleaning_fee) * rooms
  const taxRate = Number(cat?.tax_rate || 0)
  const tax = q ? q.tax : Math.round(subtotal * taxRate / 100)            // thuế của loại phòng
  const extraFee = q ? q.extra_fee : Number(cat?.extra_fee || 0) * nights * rooms   // phí / đêm / phòng
  const grand = q ? q.total : subtotal + cleaning + service + tax + extraFee
  // Các đêm có giá đặc biệt (cuối tuần, lễ – tết, mùa cao điểm), gộp theo nhãn
  const special = q ? Object.values(q.nightly.filter((n) => n.label).reduce((acc, n) => {
    const k = `${n.label}|${n.percent}`; (acc[k] ||= { label: n.label, percent: n.percent, count: 0 }).count++; return acc
  }, {})) : []
  const occupancyNote = q && q.base_price !== Number(cat?.price_per_night)

  const submit = async () => {
    if (!user) return navigate('/login', { state: { from: location } })
    if (!isGuest) return toast.error(tr('Chỉ tài khoản khách thuê mới được đặt phòng.', 'Only guest accounts can make bookings.'))
    setLoading(true)
    try {
      const b = await bookingApi.create({
        room_id: room.id, category_id: cat.id, check_in: toISO(range.from), check_out: toISO(range.to),
        adults, children, has_pets: pets, payment_method: method, note, rooms,
      })
      if (method === 'vnpay') {
        toast.success(tr('Đã giữ chỗ! Đang chuyển sang VNPay...', 'Room held! Redirecting to VNPay...'))
        const { payment_url } = await paymentApi.create(b.id, '')
        window.location.href = payment_url
        return
      }
      if (method === 'bank') return navigate(`/pay/bank/${b.id}`)
      toast.success(tr('Đặt phòng thành công! Bạn thanh toán khi đến nơi.', 'Booked! You\'ll pay at the property.'))
      navigate(`/my-bookings?highlight=${b.id}`)
    } catch (e) {
      toast.error(errorMessage(e))
    } finally { setLoading(false) }
  }

  useEffect(() => { onSummary?.({ range, nights, grand, catName: cat?.name, rooms }) }, [range, nights, grand, cat?.name, rooms]) // eslint-disable-line
  const canBook = cat && nights > 0 && catAvail?.free_units >= rooms && !tooMany && total >= rooms && method
  return (
    <div ref={boxRef} className={className} style={{ top: stickTop }}>
      <p><span className="text-2xl font-extrabold">{formatVND(cat?.price_per_night ?? room.price_per_night)}</span> <span className="text-stone-500">{tr('/ đêm', '/ night')}</span></p>

      <div className="mt-4 rounded-2xl border border-stone-300">
        <DateRangePopover value={range} onChange={setRange} blocked={blocked} months={1} popoverClass="-inset-x-3"
          renderTrigger={({ openAt, from, to, active }) => (
            <div className="grid grid-cols-2 text-left">
              {[['from', tr('Nhận phòng', 'Check-in'), from], ['to', tr('Trả phòng', 'Check-out'), to]].map(([k, label, d]) => (
                <button key={k} type="button" data-testid={`date-${k}`} onClick={() => openAt(k)}
                  className={`p-3 text-left ${k === 'from' ? 'rounded-tl-2xl border-r border-stone-300' : 'rounded-tr-2xl'} ${active === k ? 'ring-2 ring-inset ring-stone-900' : ''}`}>
                  <p className="text-[10px] font-bold uppercase">{label}</p>
                  <p className={`text-sm ${d ? '' : 'text-stone-400'}`}>{d ? formatDate(d) : tr('Chọn ngày', 'Select date')}</p>
                </button>
              ))}
            </div>
          )} />
        <div className="border-t border-stone-300 p-3">
          <p className="text-[10px] font-bold uppercase">{tr('Loại phòng', 'Room type')}</p>
          <select className="w-full bg-transparent text-sm outline-none" value={cat?.id} onChange={(e) => onCategory(Number(e.target.value))}>
            {room.categories.map((c) => {
              const a = avail?.find((x) => x.category_id === c.id)
              return <option key={c.id} value={c.id}>{c.name} · {formatVND(c.price_per_night)}{a ? (a.free_units ? tr(` · còn ${a.free_units} phòng`, ` · ${a.free_units} left`) : tr(' · hết phòng', ' · sold out')) : ''}</option>
            })}
          </select>
        </div>
        <div className="flex items-center justify-between border-t border-stone-300 p-3">
          <span><span className="block text-[10px] font-bold uppercase">{tr('Số phòng', 'Rooms')}</span>
            <span className="text-xs text-stone-500">{cat ? tr(`Tối đa ${cat.max_guests} khách / phòng`, `Up to ${cat.max_guests} guests / room`) : ''}{catAvail ? tr(` · còn ${catAvail.free_units} phòng`, ` · ${catAvail.free_units} left`) : ''}</span></span>
          <span className="flex items-center gap-3">
            <button type="button" aria-label={tr('Bớt phòng', 'Fewer rooms')} className="flex h-8 w-8 items-center justify-center rounded-full border border-stone-300 disabled:opacity-30" disabled={rooms <= 1} onClick={() => setRooms(rooms - 1)}><Minus className="h-4 w-4" /></button>
            <span className="w-4 text-center font-semibold" data-testid="rooms-count">{rooms}</span>
            <button type="button" aria-label={tr('Thêm phòng', 'More rooms')} className="flex h-8 w-8 items-center justify-center rounded-full border border-stone-300 disabled:opacity-30" disabled={rooms >= maxRooms} onClick={() => { setRooms(rooms + 1); if (adults + children < rooms + 1) setAdults(rooms + 1 - children) }}><Plus className="h-4 w-4" /></button>
          </span>
        </div>
        <div className="relative border-t border-stone-300" ref={guestRef}>
          <button type="button" className="w-full p-3 text-left" onClick={() => setShowGuests(!showGuests)}>
            <p className="text-[10px] font-bold uppercase">{tr('Khách', 'Guests')}</p>
            <p className="text-sm">{adults} {tr('người lớn', adults > 1 ? 'adults' : 'adult')}{children ? tr(`, ${children} trẻ em`, `, ${children} ${children > 1 ? 'children' : 'child'}`) : ''}{pets ? tr(', thú cưng', ', pets') : ''}</p>
          </button>
          {showGuests && (
            <div className="absolute inset-x-0 top-full z-20 mt-1 space-y-4 rounded-2xl border border-stone-200 bg-white p-4 shadow-[var(--shadow-lift)]">
              <Counter label={tr('Người lớn', 'Adults')} hint={tr('Từ 17 tuổi trở lên', 'Age 17 or above')} value={adults} min={1} max={capacity || 16} onChange={setAdults} />
              <Counter label={tr('Trẻ em', 'Children')} hint={room.allow_children ? tr('Dưới 17 tuổi', 'Under 17') : tr('Chỗ nghỉ không nhận trẻ em', 'Children not allowed here')} icon={Baby}
                value={children} min={0} max={room.allow_children ? 10 : 0} onChange={setChildren} />
              <label className={`flex items-center justify-between ${room.allow_pets ? '' : 'opacity-50'}`}>
                <span><span className="flex items-center gap-1.5 font-medium"><PawPrint className="h-4 w-4" />{tr('Mang theo thú cưng', 'Bringing pets')}</span>
                  <span className="text-xs text-stone-500">{room.allow_pets ? tr('Chủ nhà cho phép', 'Allowed by host') : tr('Chỗ nghỉ không cho phép thú cưng', 'Pets not allowed here')}</span></span>
                <input type="checkbox" className="h-5 w-5 accent-brand-600" disabled={!room.allow_pets} checked={pets} onChange={(e) => setPets(e.target.checked)} />
              </label>
            </div>
          )}
        </div>
      </div>
      {tooMany && <p className="mt-2 rounded-lg bg-amber-50 p-2 text-sm text-amber-800">{tr(`${rooms} phòng “${cat.name}” chỉ cho tối đa ${capacity} khách – hãy thêm phòng hoặc chọn loại phòng lớn hơn.`, `${rooms} × “${cat.name}” fits up to ${capacity} guests – add rooms or choose a larger room type.`)}</p>}
      {catAvail && catAvail.free_units > 0 && catAvail.free_units < rooms && <p className="mt-2 rounded-lg bg-red-50 p-2 text-sm text-red-700">{tr(`Chỉ còn ${catAvail.free_units} phòng trống trong khoảng ngày này.`, `Only ${catAvail.free_units} rooms left for these dates.`)}</p>}

      <div className="mt-4">
        <p className="mb-2 text-sm font-semibold">{tr('Phương thức thanh toán', 'Payment method')}</p>
        {!room.payment_methods.length && <p className="rounded-lg bg-amber-50 p-2 text-sm text-amber-800">{tr('Chủ nhà chưa thiết lập tài khoản nhận chuyển khoản nên chưa nhận đặt phòng trực tuyến.', 'The host hasn\'t set up a payout account yet, so online booking is unavailable.')}</p>}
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
      <textarea className="input mt-3" rows={2} placeholder={tr('Lời nhắn cho chủ nhà (không bắt buộc)', 'Message to the host (optional)')} value={note} onChange={(e) => setNote(e.target.value)} />

      {nights > 0 && cat && (
        <div className="mt-4 space-y-2 text-sm">
          {catAvail && !catAvail.free_units && <p className="rounded-lg bg-red-50 p-2 text-red-700">“{cat.name}{tr('” đã hết phòng trong khoảng ngày này.', '” is sold out for these dates.')}</p>}
          <Row label={tr(`${formatVND(avgPrice)}${special.length ? ' (trung bình)' : ''} × ${nights} đêm${rooms > 1 ? ` × ${rooms} phòng` : ''}`, `${formatVND(avgPrice)}${special.length ? ' (avg)' : ''} × ${nights} nights${rooms > 1 ? ` × ${rooms} rooms` : ''}`)} value={formatVND(subtotal)} />
          {(special.length > 0 || occupancyNote) && (
            <ul className="-mt-1 space-y-0.5 pl-3 text-xs text-stone-500" data-testid="price-notes">
              {occupancyNote && <li>{tr(`Giá cho ${Math.ceil((adults + children) / rooms)} khách/phòng: ${formatVND(q.base_price)}/đêm`, `Price for ${Math.ceil((adults + children) / rooms)} guest(s)/room: ${formatVND(q.base_price)}/night`)}</li>}
              {special.map((s) => <li key={s.label + s.percent}>{s.count} {tr('đêm', 'night(s)')} {s.label === 'Cuối tuần' ? tr('cuối tuần', 'weekend') : s.label} ({s.percent > 0 ? '+' : ''}{s.percent}%)</li>)}
            </ul>
          )}
          <Row label={rooms > 1 ? tr(`Phí dọn dẹp × ${rooms} phòng`, `Cleaning fee × ${rooms} rooms`) : tr('Phí dọn dẹp', 'Cleaning fee')} value={formatVND(cleaning)} />
          {extraFee > 0 && <Row label={tr(`Phí phòng ${formatVND(cat.extra_fee)} × ${nights} đêm${rooms > 1 ? ` × ${rooms} phòng` : ''}`, `Room fee ${formatVND(cat.extra_fee)} × ${nights} nights${rooms > 1 ? ` × ${rooms} rooms` : ''}`)} value={formatVND(extraFee)} />}
          {tax > 0 && <Row label={tr(`Thuế (${taxRate}%)`, `Tax (${taxRate}%)`)} value={formatVND(tax)} />}
          <Row label={tr('Phí dịch vụ (5%)', 'Service fee (5%)')} value={formatVND(service)} />
          <div className="border-t border-stone-200 pt-2"><Row label={<b>{tr('Tổng cộng', 'Total')}</b>} value={<b>{formatVND(grand)}</b>} /></div>
        </div>
      )}
      <div className="max-lg:sticky max-lg:bottom-0 max-lg:-mx-5 max-lg:border-t max-lg:border-stone-100 max-lg:bg-white max-lg:px-5 max-lg:pb-3">
      <button className="btn-primary mt-4 w-full rounded-xl py-3.5 text-base" disabled={!canBook || loading} onClick={submit}>
        {loading && <Spinner className="h-4 w-4 text-white" />}
        {!nights ? tr('Chọn ngày để đặt phòng', 'Select dates to book') : method === 'cash' ? tr('Đặt phòng', 'Book') : tr('Đặt phòng & thanh toán', 'Book & pay')}
      </button>
      <p className="mt-2 text-center text-xs text-stone-500">
        {method === 'cash' ? tr('Không cần trả trước – thanh toán trực tiếp khi nhận phòng.', 'No prepayment – pay directly at check-in.') : tr('Phòng được giữ 30 phút để bạn hoàn tất thanh toán.', 'Your room is held for 30 minutes while you pay.')}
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
        <button type="button" aria-label={tr(`Giảm ${label}`, `Decrease ${label}`)} className="flex h-8 w-8 items-center justify-center rounded-full border border-stone-300 disabled:opacity-30" disabled={value <= min} onClick={() => onChange(value - 1)}><Minus className="h-4 w-4" /></button>
        <span className="w-4 text-center">{value}</span>
        <button type="button" aria-label={tr(`Tăng ${label}`, `Increase ${label}`)} className="flex h-8 w-8 items-center justify-center rounded-full border border-stone-300 disabled:opacity-30" disabled={value >= max} onClick={() => onChange(value + 1)}><Plus className="h-4 w-4" /></button>
      </span>
    </div>
  )
}

function Row({ label, value }) {
  return <div className="flex justify-between"><span className="text-stone-600">{label}</span><span>{value}</span></div>
}
