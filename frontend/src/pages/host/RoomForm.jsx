import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import toast from 'react-hot-toast'
import { Baby, Banknote, CalendarX, CreditCard, ImagePlus, PawPrint, QrCode, Star, Trash2, X } from 'lucide-react'
import RoomCategories from '../../components/RoomCategories'
import PriceRules from '../../components/PriceRules'
import { hostApi, paymentApi, roomApi } from '../../api/services'
import { errorMessage } from '../../api/client'
import AmenityIcon from '../../components/AmenityIcon'
import { Badge, PageLoader, Spinner } from '../../components/ui'
import { ROOM_STATUS, ROOM_TYPES, formatDate, toISO } from '../../utils/format'

const EMPTY = { title: '', description: '', room_type: 'entire', address: '', city: '', map_url: '', price_per_night: '',
  cleaning_fee: 0, max_guests: 2, bedrooms: 1, beds: 1, bathrooms: 1, amenity_ids: [],
  tax_rate: 0, extra_fee: 0, allow_children: true, allow_pets: false, accept_vnpay: false, accept_bank_transfer: true, accept_pay_at_property: false }
const METHOD_KEY = { accept_vnpay: 'vnpay', accept_bank_transfer: 'bank', accept_pay_at_property: 'cash' }
const TOGGLES = [
  ['Chính sách lưu trú', [['allow_children', 'Nhận trẻ em dưới 17 tuổi', Baby], ['allow_pets', 'Cho phép mang thú cưng', PawPrint]]],
  ['Phương án thanh toán khách được chọn', [['accept_vnpay', 'VNPay (thẻ ATM / Visa / QR)', CreditCard],
    ['accept_bank_transfer', 'Chuyển khoản ngân hàng – mã VietQR', QrCode], ['accept_pay_at_property', 'Thanh toán khi đến nơi', Banknote]]],
]

export default function RoomForm() {
  const { id } = useParams()
  const isEdit = Boolean(id)
  const navigate = useNavigate()
  const [form, setForm] = useState(EMPTY)
  const [room, setRoom] = useState(null)
  const [amenities, setAmenities] = useState([])
  const [files, setFiles] = useState([])
  const [saving, setSaving] = useState(false)
  const [blocks, setBlocks] = useState([])
  const [enabled, setEnabled] = useState(null)   // phương thức hệ thống đang mở
  const [block, setBlock] = useState({ start_date: '', end_date: '', reason: '' })

  const loadRoom = () => hostApi.room(id).then((r) => {
    setRoom(r)
    const one = r.categories?.length === 1 ? r.categories[0] : null   // 1 loại phòng: giá / thuế / phí sửa ngay tại đây
    setForm({ ...EMPTY, ...Object.fromEntries(Object.keys(EMPTY).map((k) => [k, r[k] ?? EMPTY[k]])), amenity_ids: r.amenities.map((a) => a.id),
      tax_rate: one ? Number(one.tax_rate) : 0, extra_fee: one ? Number(one.extra_fee) : 0, price_per_night: one ? one.price_per_night : r.price_per_night })
  })
  const multiCats = isEdit && room?.categories?.length > 1
  useEffect(() => {
    roomApi.amenities().then(setAmenities)
    paymentApi.methods().then((r) => setEnabled(r.enabled)).catch(() => setEnabled(null))
    if (isEdit) { loadRoom(); hostApi.blockedDates(id).then(setBlocks) }
  }, [id]) // eslint-disable-line react-hooks/exhaustive-deps

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const toggleAmenity = (aid) => setForm({ ...form, amenity_ids: form.amenity_ids.includes(aid) ? form.amenity_ids.filter((x) => x !== aid) : [...form.amenity_ids, aid] })
  const pickFiles = (e) => { setFiles([...files, ...Array.from(e.target.files)]); e.target.value = '' }

  const submit = async (e) => {
    e.preventDefault()
    if (!isEdit && !files.length) return toast.error('Vui lòng chọn ít nhất 1 ảnh.')
    const fd = new FormData()
    Object.entries(form).forEach(([k, v]) => multiCats && ['price_per_night', 'tax_rate', 'extra_fee'].includes(k) ? null : k === 'amenity_ids' ? v.forEach((x) => fd.append(k, x)) : fd.append(k, typeof v === 'boolean' ? (v ? 'true' : 'false') : v))
    files.forEach((f) => fd.append('images', f))
    setSaving(true)
    try {
      if (isEdit) { await hostApi.updateRoom(id, fd); toast.success('Đã lưu thay đổi.'); setFiles([]); loadRoom() }
      else { await hostApi.createRoom(fd); toast.success('Đã đăng phòng – chờ quản trị viên duyệt.'); navigate('/host/rooms') }
    } catch (err) { toast.error(errorMessage(err)) } finally { setSaving(false) }
  }

  const imgAction = async (fn, msg) => { try { await fn(); toast.success(msg); loadRoom() } catch (e) { toast.error(errorMessage(e)) } }
  const addBlock = async () => {
    try { await hostApi.addBlockedDate(id, block); setBlock({ start_date: '', end_date: '', reason: '' }); setBlocks(await hostApi.blockedDates(id)); toast.success('Đã chặn ngày.') }
    catch (e) { toast.error(errorMessage(e)) }
  }

  if (isEdit && !room) return <PageLoader />
  return (
    <form onSubmit={submit} className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">{isEdit ? 'Chỉnh sửa phòng' : 'Đăng phòng mới'}</h1>
          {room && <div className="mt-1 flex items-center gap-2"><Badge status={room.status} map={ROOM_STATUS} />{room.reject_reason && <span className="text-sm text-red-600">Lý do: {room.reject_reason}</span>}</div>}
        </div>
        <button className="btn-primary" disabled={saving}>{saving && <Spinner className="h-4 w-4 text-white" />}{isEdit ? 'Lưu thay đổi' : 'Đăng phòng'}</button>
      </div>

      <div className="card space-y-4 p-6">
        <h2 className="font-semibold">Thông tin cơ bản</h2>
        <div><label className="label">Tiêu đề *</label><input className="input" required value={form.title} onChange={set('title')} placeholder="VD: Căn hộ view biển 2 phòng ngủ" /></div>
        <div><label className="label">Mô tả *</label><textarea className="input" rows={5} required value={form.description} onChange={set('description')} /></div>
        <div className="grid gap-4 sm:grid-cols-3">
          <div><label className="label">Loại chỗ ở</label><select className="input" value={form.room_type} onChange={set('room_type')}>{ROOM_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}</select></div>
          <div><label className="label">Thành phố *</label><input className="input" required value={form.city} onChange={set('city')} /></div>
          <div><label className="label">Địa chỉ *</label><input className="input" required value={form.address} onChange={set('address')} /></div>
        </div>
        <div>
          <label className="label">Liên kết Google Maps <span className="font-normal text-stone-400">(không bắt buộc)</span></label>
          <div className="flex gap-2">
            <input className="input" type="url" value={form.map_url} onChange={set('map_url')} placeholder="https://maps.app.goo.gl/… hoặc https://www.google.com/maps/…" />
            <a className="btn-outline shrink-0 rounded-xl" target="_blank" rel="noopener noreferrer"
              href={form.map_url || `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent([form.address, form.city, 'Việt Nam'].filter(Boolean).join(', '))}`}>Kiểm tra</a>
          </div>
          <p className="mt-1 text-xs text-stone-500">Mở Google Maps → tìm chỗ ở → Chia sẻ → Sao chép liên kết rồi dán vào đây. Bỏ trống thì hệ thống tự tìm theo địa chỉ và thành phố.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
          {multiCats ? (
            <div className="lg:col-span-6 rounded-xl bg-stone-50 p-3 text-sm text-stone-600">
              Giá từ <b className="text-stone-900">{Number(form.price_per_night).toLocaleString('vi-VN')} ₫</b>/đêm (giá thấp nhất trong {room.categories.length} loại phòng).
              Mỗi loại phòng có giá, thuế và phí riêng – <button type="button" className="font-semibold text-brand-600 underline" onClick={() => document.getElementById('room-categories')?.scrollIntoView({ behavior: 'smooth' })}>sửa ở mục Loại phòng bên dưới</button>.
            </div>
          ) : <>
            <div className="lg:col-span-2"><label className="label">Giá / đêm (VND) *</label><input className="input" type="number" min="1" required value={form.price_per_night} onChange={set('price_per_night')} data-testid="room-price" /></div>
            <div><label className="label">Thuế (%)</label><input className="input" type="number" min="0" max="100" step="0.1" value={form.tax_rate} onChange={set('tax_rate')} data-testid="room-tax" /></div>
            <div><label className="label">Phí / đêm (VND)</label><input className="input" type="number" min="0" step="1000" value={form.extra_fee} onChange={set('extra_fee')} data-testid="room-fee" /></div>
          </>}
          <div className="lg:col-span-2"><label className="label">Phí dọn dẹp (VND)</label><input className="input" type="number" min="0" value={form.cleaning_fee} onChange={set('cleaning_fee')} /></div>
          <div><label className="label">Khách tối đa</label><input className="input" type="number" min="1" value={form.max_guests} onChange={set('max_guests')} /></div>
          <div><label className="label">Phòng ngủ</label><input className="input" type="number" min="0" value={form.bedrooms} onChange={set('bedrooms')} /></div>
          <div><label className="label">Giường</label><input className="input" type="number" min="1" value={form.beds} onChange={set('beds')} /></div>
          <div><label className="label">Phòng tắm</label><input className="input" type="number" min="0" value={form.bathrooms} onChange={set('bathrooms')} /></div>
        </div>
      </div>

      <div className="card grid gap-6 p-6 md:grid-cols-2">
        {TOGGLES.map(([title, items]) => (
          <div key={title}>
            <h2 className="mb-3 font-semibold">{title}</h2>
            <div className="space-y-2">
              {items.map(([k, label, Icon]) => {
                const off = enabled && METHOD_KEY[k] && !enabled.includes(METHOD_KEY[k])
                return (
                  <label key={k} className={`flex items-center justify-between gap-3 rounded-xl border px-4 py-3 text-sm transition ${off ? 'cursor-not-allowed border-dashed border-stone-200 bg-stone-50 text-stone-400' : form[k] ? 'cursor-pointer border-stone-900 bg-stone-50' : 'cursor-pointer border-stone-200'}`}>
                    <span className="flex min-w-0 items-center gap-2"><Icon className="h-4 w-4 shrink-0" />
                      <span>{label}{off && <span className="block text-xs">Hệ thống đang tạm ngưng – lựa chọn của bạn được giữ lại{form[k] ? ' (đang bật)' : ''}</span>}</span></span>
                    <input type="checkbox" className="h-5 w-5 shrink-0 accent-brand-600 disabled:opacity-40" disabled={off} checked={!!form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.checked })} />
                  </label>
                )
              })}
            </div>
          </div>
        ))}
        <p className="text-xs text-stone-500 md:col-span-2">Chuyển khoản VietQR chỉ hiển thị cho khách khi bạn đã khai báo tài khoản ngân hàng ở trang “Nhận thanh toán”.</p>
      </div>

      {isEdit
        ? <><RoomCategories roomId={Number(id)} onChange={loadRoom} /><PriceRules roomId={Number(id)} categories={room?.categories || []} /></>
        : <p className="rounded-2xl bg-blue-50 p-4 text-sm text-blue-900">Sau khi đăng, hệ thống tạo sẵn một loại phòng theo giá, thuế, phí và sức chứa ở trên. Bạn có thể vào “Chỉnh sửa” để thêm các loại phòng khác (đơn, đôi, gia đình...), mỗi loại có giá, thuế, phí, tiện nghi, hướng nhìn, mô tả riêng và danh sách số phòng cụ thể.</p>}

      <div className="card p-6">
        <h2 className="mb-4 font-semibold">Tiện ích</h2>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
          {amenities.map((a) => (
            <button type="button" key={a.id} onClick={() => toggleAmenity(a.id)}
              className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-sm ${form.amenity_ids.includes(a.id) ? 'border-stone-900 bg-stone-50 font-medium' : 'border-stone-200'}`}>
              <AmenityIcon name={a.icon} className="h-4 w-4" />{a.name}
            </button>
          ))}
        </div>
      </div>

      <div className="card p-6">
        <h2 className="mb-1 font-semibold">Hình ảnh</h2>
        <p className="mb-4 text-sm text-stone-500">Tối thiểu 1 ảnh, tối đa 20 ảnh, mỗi ảnh ≤ 5MB. Ảnh có ★ là ảnh bìa.</p>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
          {room?.images.map((img) => (
            <div key={img.id} className="group relative aspect-[4/3] overflow-hidden rounded-xl bg-stone-100">
              <img src={img.image} alt="" className="h-full w-full object-cover" />
              {img.is_cover && <span className="absolute left-2 top-2 rounded-full bg-white px-2 py-0.5 text-xs font-semibold">★ Ảnh bìa</span>}
              <div className="absolute inset-x-0 bottom-0 flex justify-end gap-1 bg-gradient-to-t from-black/60 p-2 opacity-0 transition group-hover:opacity-100">
                {!img.is_cover && <button type="button" title="Đặt làm ảnh bìa" className="rounded-full bg-white p-1.5" onClick={() => imgAction(() => hostApi.setCover(id, img.id), 'Đã đổi ảnh bìa')}><Star className="h-4 w-4" /></button>}
                <button type="button" title="Xóa ảnh" className="rounded-full bg-white p-1.5 text-red-600" onClick={() => imgAction(() => hostApi.deleteImage(id, img.id), 'Đã xóa ảnh')}><Trash2 className="h-4 w-4" /></button>
              </div>
            </div>
          ))}
          {files.map((f, i) => (
            <div key={i} className="relative aspect-[4/3] overflow-hidden rounded-xl ring-2 ring-brand-500">
              <img src={URL.createObjectURL(f)} alt="" className="h-full w-full object-cover" />
              <span className="absolute left-2 top-2 rounded-full bg-brand-600 px-2 py-0.5 text-xs text-white">Mới</span>
              <button type="button" className="absolute right-2 top-2 rounded-full bg-white p-1" onClick={() => setFiles(files.filter((_, j) => j !== i))}><X className="h-4 w-4" /></button>
            </div>
          ))}
          <label className="flex aspect-[4/3] cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-stone-300 text-sm text-stone-500 hover:border-stone-500">
            <ImagePlus className="mb-1 h-6 w-6" />Chọn ảnh
            <input type="file" accept="image/*" multiple className="hidden" onChange={pickFiles} />
          </label>
        </div>
      </div>

      {isEdit && (
        <div className="card p-6">
          <h2 className="mb-1 font-semibold">Lịch phòng – chặn ngày</h2>
          <p className="mb-4 text-sm text-stone-500">Những ngày bị chặn sẽ không cho khách đặt (bảo trì, sử dụng riêng...).</p>
          <div className="grid gap-3 sm:grid-cols-[1fr_1fr_2fr_auto]">
            <input type="date" className="input" min={toISO(new Date())} value={block.start_date} onChange={(e) => setBlock({ ...block, start_date: e.target.value })} />
            <input type="date" className="input" min={block.start_date} value={block.end_date} onChange={(e) => setBlock({ ...block, end_date: e.target.value })} />
            <input className="input" placeholder="Lý do" value={block.reason} onChange={(e) => setBlock({ ...block, reason: e.target.value })} />
            <button type="button" className="btn-outline" disabled={!block.start_date || !block.end_date} onClick={addBlock}><CalendarX className="h-4 w-4" />Chặn</button>
          </div>
          <div className="mt-4 space-y-2">
            {blocks.map((b) => (
              <div key={b.id} className="flex items-center justify-between rounded-lg bg-stone-50 px-3 py-2 text-sm">
                <span>{formatDate(b.start_date)} → {formatDate(b.end_date)} {b.reason && <span className="text-stone-500">· {b.reason}</span>}</span>
                <button type="button" className="text-red-600" onClick={async () => { await hostApi.deleteBlockedDate(id, b.id); setBlocks(await hostApi.blockedDates(id)) }}><Trash2 className="h-4 w-4" /></button>
              </div>
            ))}
          </div>
        </div>
      )}
    </form>
  )
}
