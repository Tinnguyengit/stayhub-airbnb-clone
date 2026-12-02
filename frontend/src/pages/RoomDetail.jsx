import { useEffect, useState } from 'react'
import { useParams, useSearchParams } from 'react-router-dom'
import { Link } from 'react-router-dom'
import toast from 'react-hot-toast'
import { Award, ArrowRight, Baby, BedDouble, CalendarCheck, Check, ChevronRight, DoorOpen, ExternalLink, Heart, KeyRound, MapPin, PawPrint, Ruler, Share2, ShieldCheck, ShowerHead, Sparkles, Users, Wallet, X } from 'lucide-react'
import useFavorites from '../hooks/useFavorites'
import { reviewApi, roomApi } from '../api/services'
import ImageGallery from '../components/ImageGallery'
import BookingWidget from '../components/BookingWidget'
import AmenityIcon from '../components/AmenityIcon'
import ReviewList from '../components/ReviewList'
import MapLink from '../components/MapLink'
import CategoryDetail, { CategoryHighlights } from '../components/CategoryDetail'
import { EmptyState, PageLoader, Rating } from '../components/ui'
import { PAYMENT_METHODS, formatDate, formatVND, kindLabel, roomTypeLabel } from '../utils/format'
import { tr } from '../i18n'

export default function RoomDetail() {
  const { id } = useParams()
  const [params] = useSearchParams()
  const [room, setRoom] = useState(null)
  const [reviews, setReviews] = useState(null)
  const [error, setError] = useState(false)
  const [categoryId, setCategoryId] = useState(null)
  const [detail, setDetail] = useState(null)       // loại phòng đang xem chi tiết
  const [sheet, setSheet] = useState(false)      // bảng đặt phòng trượt lên trên điện thoại
  const [summary, setSummary] = useState(null)
  const [pulse, setPulse] = useState(0)
  const fav = useFavorites()

  useEffect(() => {
    roomApi.get(id).then(setRoom).catch(() => setError(true))
    reviewApi.forRoom(id).then(setReviews)
  }, [id])

  useEffect(() => {
    if (!sheet) return
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    window.dispatchEvent(new CustomEvent('stayhub:sheet', { detail: true }))
    return () => { document.body.style.overflow = prev; window.dispatchEvent(new CustomEvent('stayhub:sheet', { detail: false })) }
  }, [sheet])

  if (error) return <div className="container-page py-16"><EmptyState icon={DoorOpen} title={tr('Không tìm thấy phòng', 'Stay not found')}>{tr('Phòng có thể đã bị ẩn hoặc chưa được duyệt.', 'It may be hidden or not approved yet.')}</EmptyState></div>
  if (!room) return <PageLoader />

  return (
    <div className="container-page py-6">
      <nav className="mb-3 flex items-center gap-1 text-sm text-stone-500">
        <Link to="/" className="hover:text-stone-900">{tr('Trang chủ', 'Home')}</Link><ChevronRight className="h-3.5 w-3.5" />
        <Link to={`/?location=${room.city}`} className="hover:text-stone-900">{room.city}</Link><ChevronRight className="h-3.5 w-3.5" />
        <span className="truncate text-stone-800">{room.title}</span>
      </nav>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-stone-900 sm:text-3xl">{room.title}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
            <Rating value={room.avg_rating} count={room.review_count} />
            {room.avg_rating >= 4.8 && <span className="flex items-center gap-1 font-medium text-stone-800"><Award className="h-4 w-4 text-brand-600" />{tr('Được khách yêu thích', 'Guest favourite')}</span>}
            <MapLink href={room.map_link} title={tr('Xem trên Google Maps', 'View on Google Maps')} data-testid="address-map-link"
              className="flex items-center gap-1 text-stone-600 underline-offset-2 hover:text-stone-900 hover:underline"><MapPin className="h-4 w-4" />{room.address}, {room.city}</MapLink>
          </div>
        </div>
        <div className="flex gap-1">
          <button className="btn-ghost underline-offset-2 hover:underline" onClick={() => { navigator.clipboard?.writeText(window.location.href); toast.success(tr('Đã sao chép liên kết', 'Link copied')) }}><Share2 className="h-4 w-4" />{tr('Chia sẻ', 'Share')}</button>
          <button className="btn-ghost underline-offset-2 hover:underline" onClick={() => fav.toggle(room.id)}><Heart className={`h-4 w-4 ${fav.has(room.id) ? 'fill-brand-600 text-brand-600' : ''}`} />{fav.has(room.id) ? tr('Đã lưu', 'Saved') : tr('Lưu', 'Save')}</button>
        </div>
      </div>
      <div className="mt-5" />
      <ImageGallery images={room.images} title={room.title} />

      <div className="mt-8 grid gap-10 lg:grid-cols-[1fr_380px]">
        <div>
          <div className="flex items-center justify-between border-b border-stone-200 pb-6">
            <div>
              <h2 className="text-xl font-semibold">{roomTypeLabel(room.room_type)} {tr('· Chủ nhà', '· Hosted by')} {room.host.full_name}</h2>
              <div className="mt-2 flex flex-wrap gap-4 text-sm text-stone-600">
                <span className="flex items-center gap-1"><Users className="h-4 w-4" />{room.max_guests} {tr('khách', 'guests')}</span>
                <span className="flex items-center gap-1"><DoorOpen className="h-4 w-4" />{room.bedrooms} {tr('phòng ngủ', 'bedrooms')}</span>
                <span className="flex items-center gap-1"><BedDouble className="h-4 w-4" />{room.beds} {tr('giường', 'beds')}</span>
                <span className="flex items-center gap-1"><ShowerHead className="h-4 w-4" />{room.bathrooms} {tr('phòng tắm', 'bathrooms')}</span>
              </div>
            </div>
            <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-stone-800 text-lg font-semibold text-white">{room.host.full_name.split(' ').pop()[0]}</span>
          </div>

          <div className="space-y-5 border-b border-stone-200 py-6">
            {[
              { icon: KeyRound, t: tr('Tự nhận phòng', 'Self check-in'), d: tr('Nhận phòng dễ dàng sau 14:00 với hướng dẫn từ chủ nhà.', 'Easy check-in after 14:00 with the host\'s instructions.') },
              { icon: ShieldCheck, t: tr('Đặt là có phòng – không cần chờ duyệt', 'Instant booking – no approval needed'), d: tr(`Còn phòng trống là giữ chỗ ngay. Thanh toán: ${room.payment_methods.map((m) => PAYMENT_METHODS[m].label).join(', ')}.`, `Free rooms are held instantly. Payment: ${room.payment_methods.map((m) => PAYMENT_METHODS[m].label).join(', ')}.`) },
              { icon: CalendarCheck, t: tr('Hủy miễn phí trước 3 ngày', 'Free cancellation up to 3 days before'), d: tr('Hoàn 100% nếu hủy trước ngày nhận phòng ít nhất 3 ngày.', '100% refund if you cancel at least 3 days before check-in.') },
            ].map((h) => (
              <div key={h.t} className="flex gap-4"><h.icon className="mt-0.5 h-6 w-6 shrink-0 text-stone-700" strokeWidth={1.6} />
                <div><p className="font-semibold text-stone-900">{h.t}</p><p className="text-sm text-stone-500">{h.d}</p></div></div>
            ))}
          </div>

          <div className="border-b border-stone-200 py-6">
            <h3 className="mb-4 text-lg font-semibold">{tr('Chọn loại phòng', 'Choose a room type')}</h3>
            <div className="space-y-3">
              {room.categories.map((c) => {
                const active = (categoryId ?? room.categories[0]?.id) === c.id
                return (
                  <div role="button" tabIndex={0} key={c.id} onClick={() => { setCategoryId(c.id); setDetail(c) }}
                    onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setCategoryId(c.id); setDetail(c) } }}
                    data-testid="category-card"
                    className={`flex w-full cursor-pointer flex-wrap items-center justify-between gap-3 rounded-2xl border p-4 text-left transition ${active ? 'border-stone-900 bg-white shadow-sm ring-1 ring-stone-900' : 'border-stone-200 bg-white hover:border-stone-400'}`}>
                    {c.images?.[0] && <img src={c.images[0].image} alt="" className="h-20 w-24 shrink-0 rounded-xl object-cover sm:h-24 sm:w-32" />}
                    <div className="min-w-0 flex-1">
                      <p className="font-semibold text-stone-900">{c.name} <span className="ml-1 rounded-full bg-stone-100 px-2 py-0.5 text-xs font-medium text-stone-600">{kindLabel(c.kind, c.kind_display)}</span></p>
                      <p className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-sm text-stone-500">
                        <span className="flex items-center gap-1"><Users className="h-4 w-4" />{tr('Tối đa', 'Maximum')} {c.max_guests} {tr('khách', 'guests')}</span>
                        {c.beds && <span className="flex items-center gap-1"><BedDouble className="h-4 w-4" />{c.beds}</span>}
                        {c.area && <span className="flex items-center gap-1"><Ruler className="h-4 w-4" />{c.area} m²</span>}
                        <span className="flex items-center gap-1"><DoorOpen className="h-4 w-4" />{c.unit_count} {tr('phòng', 'rooms')}</span>
                      </p>
                      {(c.view || c.room_amenities?.length > 0 || c.bathroom_items?.length > 0) && <div className="mt-2"><CategoryHighlights c={{ ...c, area: null }} max={3} /></div>}
                      <button type="button" className="mt-2 text-sm font-semibold text-stone-900 underline underline-offset-2 hover:text-brand-600" data-testid="category-detail-btn"
                        onClick={(e) => { e.stopPropagation(); setDetail(c) }}>{tr('Xem chi tiết phòng', 'Room details')}</button>
                    </div>
                    <div className="text-right">
                      <p className="text-lg font-bold">{formatVND(c.price_per_night)}<span className="text-sm font-normal text-stone-500"> {tr('/ đêm', '/ night')}</span></p>
                      {(Number(c.tax_rate) > 0 || Number(c.extra_fee) > 0) && <p className="text-xs text-stone-500">{tr('+ thuế & phí', '+ taxes & fees')}</p>}
                      {active && <p className="flex items-center justify-end gap-1 text-xs font-semibold text-brand-600"><Check className="h-3.5 w-3.5" />{tr('Đang chọn', 'Selected')}</p>}
                    </div>
                  </div>
                )
              })}
            </div>
            <div className="mt-5 flex flex-wrap gap-2 text-sm">
              <span className={`flex items-center gap-1.5 rounded-full px-3 py-1.5 ${room.allow_children ? 'bg-emerald-50 text-emerald-800' : 'bg-stone-100 text-stone-500 line-through'}`}><Baby className="h-4 w-4" />{tr('Nhận trẻ em dưới 17 tuổi', 'Children under 17 welcome')}</span>
              <span className={`flex items-center gap-1.5 rounded-full px-3 py-1.5 ${room.allow_pets ? 'bg-emerald-50 text-emerald-800' : 'bg-stone-100 text-stone-500 line-through'}`}><PawPrint className="h-4 w-4" />{tr('Cho mang thú cưng', 'Pets allowed')}</span>
              {room.payment_methods.map((m) => <span key={m} className="flex items-center gap-1.5 rounded-full bg-blue-50 px-3 py-1.5 text-blue-800"><Wallet className="h-4 w-4" />{PAYMENT_METHODS[m].label}</span>)}
            </div>
          </div>

          <div className="border-b border-stone-200 py-6">
            <h3 className="mb-2 text-lg font-semibold">{tr('Giới thiệu chỗ ở', 'About this place')}</h3>
            <p className="whitespace-pre-line leading-relaxed text-stone-700">{room.description}</p>
          </div>

          <div className="border-b border-stone-200 py-6">
            <h3 className="mb-4 text-lg font-semibold">{tr('Tiện ích', 'Amenities')}</h3>
            <div className="grid grid-cols-2 gap-3">
              {room.amenities.map((a) => <div key={a.id} className="flex items-center gap-3 rounded-xl border border-stone-200 bg-white px-4 py-3 text-stone-700"><AmenityIcon name={a.icon} />{a.name}</div>)}
            </div>
          </div>

          <div className="border-b border-stone-200 py-6">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-lg font-semibold">{tr('Vị trí', 'Location')}</h3>
              <MapLink href={room.map_link} className="btn-outline rounded-xl px-3 py-1.5 text-sm" data-testid="google-maps-link">
                <MapPin className="h-4 w-4" />{tr('Mở trong Google Maps', 'Open in Google Maps')}<ExternalLink className="h-3.5 w-3.5" /></MapLink>
            </div>
            <MapLink href={room.map_link} className="mb-3 flex items-start gap-2 text-sm text-stone-600 underline-offset-2 hover:text-stone-900 hover:underline"><MapPin className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />{room.address}, {room.city}</MapLink>
            <div className="overflow-hidden rounded-2xl border border-stone-200 bg-stone-100">
              <iframe title={tr('Bản đồ vị trí chỗ ở', 'Map of the stay')} src={room.map_embed} className="block h-72 w-full sm:h-80" loading="lazy"
                referrerPolicy="no-referrer-when-downgrade" allowFullScreen />
            </div>
          </div>

          <div className="py-6">
            <h3 className="mb-4 text-lg font-semibold"><Rating value={room.avg_rating} count={room.review_count} size="lg" /></h3>
            <ReviewList data={reviews} onPage={(p) => reviewApi.forRoom(id, p).then(setReviews)} />
            <div className="card mt-8 flex items-center gap-5 p-6">
              <span className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-stone-700 to-stone-900 text-2xl font-bold text-white">{room.host.full_name.split(' ').pop()[0]}</span>
              <div className="flex-1">
                <p className="text-lg font-bold">{tr('Chủ nhà', 'Hosts')} {room.host.full_name}</p>
                <p className="text-sm text-stone-500">{tr('Tham gia từ', 'Joined')} {formatDate(room.host.date_joined, 'MM/yyyy')} {tr('· Phản hồi trong vòng 1 giờ', '· Responds within 1 hour')}</p>
              </div>
              <span className="hidden items-center gap-1 rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700 sm:flex"><Sparkles className="h-3.5 w-3.5" />{tr('Chủ nhà xác thực', 'Verified hosts')}</span>
            </div>
          </div>
        </div>
        {/* Desktop: cột bên phải (sticky). Điện thoại: bảng trượt từ dưới lên khi bấm “Đặt phòng”. */}
        <div className={sheet ? 'fixed inset-0 z-[60] flex items-end bg-stone-950/50 backdrop-blur-[2px] lg:static lg:z-auto lg:block lg:bg-transparent lg:backdrop-blur-none' : 'hidden lg:block'}
          onClick={() => setSheet(false)}>
          <div className="max-h-[92dvh] w-full overflow-y-auto rounded-t-3xl bg-white pb-[env(safe-area-inset-bottom)] lg:h-full lg:max-h-none lg:overflow-visible lg:rounded-none lg:bg-transparent lg:pb-0"
            onClick={(e) => e.stopPropagation()}>
            <div className="sticky top-0 z-10 flex items-center justify-between border-b border-stone-100 bg-white px-5 py-3 lg:hidden">
              <span className="mx-auto h-1.5 w-10 rounded-full bg-stone-300" />
              <button type="button" aria-label={tr('Đóng', 'Close')} onClick={() => setSheet(false)} className="absolute right-3 rounded-full p-2 hover:bg-stone-100"><X className="h-5 w-5" /></button>
            </div>
            <BookingWidget room={room} initial={Object.fromEntries(params)} categoryId={categoryId ?? room.categories[0]?.id} onCategory={setCategoryId}
              onSummary={setSummary}
              className={sheet ? 'p-5 lg:card lg:sticky lg:top-24 lg:rounded-3xl lg:p-6 lg:shadow-[var(--shadow-lift)]' : 'card sticky top-24 rounded-3xl p-6 shadow-[var(--shadow-lift)]'} />
          </div>
        </div>
      </div>

      {/* Thanh đặt phòng nổi ở đáy màn hình (điện thoại / máy tính bảng) */}
      <div className="h-24 lg:hidden" />
      {!sheet && <MobileBookBar room={room} cat={room.categories.find((c) => c.id === (categoryId ?? room.categories[0]?.id))}
        summary={summary} pulse={pulse} onOpen={() => setSheet(true)} />}
      <CategoryDetail c={detail} onClose={() => setDetail(null)} fallbackImages={room.images.map((x) => x.image)} rules={room.price_rules}
        onPick={(c) => { setCategoryId(c.id); setPulse((n) => n + 1) }} />
    </div>
  )
}

function MobileBookBar({ room, cat, summary, pulse, onOpen }) {
  const nights = summary?.nights || 0
  return (
    <div className="fixed inset-x-0 bottom-0 z-50 border-t border-stone-200 bg-white/95 px-4 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3 shadow-[0_-8px_30px_rgba(0,0,0,0.08)] backdrop-blur lg:hidden">
      <div className="mx-auto flex max-w-3xl items-center gap-3">
        <div key={pulse} className="min-w-0 flex-1 animate-fade-up">
          <p className="truncate text-xs font-medium text-stone-500">{summary?.rooms > 1 ? `${summary.rooms} × ` : ''}{cat?.name || room.title}</p>
          {nights ? (
            <p className="truncate"><b className="text-lg">{formatVND(summary.grand)}</b> <span className="text-sm text-stone-500">· {nights} {tr('đêm', 'nights')}</span></p>
          ) : (
            <p className="truncate"><b className="text-lg">{formatVND(cat?.price_per_night ?? room.price_per_night)}</b> <span className="text-sm text-stone-500">{tr('/ đêm', '/ night')}</span></p>
          )}
          {nights > 0 && <p className="truncate text-xs text-stone-500">{formatDate(summary.range.from)} → {formatDate(summary.range.to)}</p>}
        </div>
        <button type="button" onClick={onOpen} className="btn-primary shrink-0 rounded-xl px-6 py-3 text-base">
          {nights ? tr('Đặt ngay', 'Book now') : tr('Đặt phòng', 'Book')}<ArrowRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  )
}
