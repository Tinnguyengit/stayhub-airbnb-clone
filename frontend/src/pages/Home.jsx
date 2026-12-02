import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  ArrowRight, ChevronLeft, ChevronRight, Baby, BadgeCheck, Building2, CalendarDays, CreditCard, DoorOpen, Home as HomeIcon,
  MapPin, MessageSquareHeart, PawPrint, Search, ShieldCheck, SlidersHorizontal, Sparkles, Star,
  Minus, Plus, Users, Waves, X,
} from 'lucide-react'
import { roomApi } from '../api/services'
import RoomCard from '../components/RoomCard'
import AmenityIcon from '../components/AmenityIcon'
import { EmptyState, Modal, Pagination } from '../components/ui'
import DateRangePopover from '../components/DateRangePopover'
import { ROOM_TYPES, formatCompact, formatDate, formatVND, toISO } from '../utils/format'
import { parseISO } from 'date-fns'
import { tr } from '../i18n'

const CITIES = ['Hà Nội', 'TP. Hồ Chí Minh', 'Đà Nẵng', 'Đà Lạt', 'Nha Trang', 'Hội An', 'Phú Quốc', 'Sa Pa']
const FILTER_KEYS = ['min_price', 'max_price', 'room_type', 'bedrooms', 'amenities', 'children', 'pets', 'ordering']
const CATEGORIES = [
  { key: 'all', get label() { return tr('Tất cả', 'All') }, icon: Sparkles, apply: {} },
  { key: 'entire', get label() { return tr('Toàn bộ căn hộ', 'Entire place') }, icon: HomeIcon, apply: { room_type: 'entire' } },
  { key: 'private', get label() { return tr('Phòng riêng', 'Private room') }, icon: DoorOpen, apply: { room_type: 'private' } },
  { key: 'shared', get label() { return tr('Phòng chung', 'Shared room') }, icon: Users, apply: { room_type: 'shared' } },
  { key: 'pool', get label() { return tr('Có hồ bơi', 'With pool') }, icon: Waves, amenity: 'Hồ bơi' },
  { key: 'pet', get label() { return tr('Cho thú cưng', 'Pet-friendly') }, icon: PawPrint, apply: { pets: 'true' } },
  { key: 'kids', get label() { return tr('Hợp với trẻ em', 'Kid-friendly') }, icon: Baby, apply: { children: '1' } },
  { key: 'big', get label() { return tr('Nhóm đông', 'Large groups') }, icon: Building2, apply: { guests: '6' } },
]

export default function Home() {
  const [params, setParams] = useSearchParams()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [amenities, setAmenities] = useState([])
  const [cities, setCities] = useState([])
  const [stats, setStats] = useState(null)
  const [showcase, setShowcase] = useState([])
  const [showFilter, setShowFilter] = useState(false)
  const [form, setForm] = useState(() => Object.fromEntries(params.entries()))
  const resultsRef = useRef(null)
  const page = Number(params.get('page') || 1)
  const hasQuery = [...params.keys()].some((k) => k !== 'page')

  useEffect(() => {
    roomApi.amenities().then(setAmenities)
    roomApi.cities().then(setCities)
    roomApi.stats().then(setStats)
    roomApi.list({ ordering: '-avg_rating', page_size: 3 }).then((d) => setShowcase(d.results))
  }, [])
  useEffect(() => {
    setLoading(true)
    roomApi.list(Object.fromEntries(params.entries())).then(setData).finally(() => setLoading(false))
  }, [params])

  const apply = (next, scroll = true) => {
    const clean = Object.fromEntries(Object.entries(next).filter(([, v]) => v !== '' && v != null))
    delete clean.page
    setParams(clean)
    if (scroll) setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 50)
  }
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const activeFilters = FILTER_KEYS.filter((k) => params.get(k) && k !== 'ordering').length
  const selectedAmenities = useMemo(() => (form.amenities ? form.amenities.split(',') : []), [form.amenities])
  const toggleAmenity = (id) => {
    const s = new Set(selectedAmenities)
    if (s.has(String(id))) s.delete(String(id)); else s.add(String(id))
    setForm({ ...form, amenities: [...s].join(',') })
  }
  const amenityId = (name) => amenities.find((a) => a.name === name)?.id
  const activeCategory = CATEGORIES.find((c) => {
    if (c.amenity) return params.get('amenities') === String(amenityId(c.amenity))
    const keys = Object.keys(c.apply)
    if (!keys.length) return !params.get('room_type') && !params.get('amenities') && !params.get('guests') && !params.get('pets') && !params.get('children')
    return keys.every((k) => params.get(k) === c.apply[k])
  })?.key
  const pickCategory = (c) => {
    const base = Object.fromEntries(params.entries())
    delete base.room_type; delete base.amenities; delete base.guests; delete base.pets; delete base.children
    const next = c.amenity ? { ...base, amenities: amenityId(c.amenity) } : { ...base, ...c.apply }
    setForm({ ...form, room_type: next.room_type || '', amenities: next.amenities ? String(next.amenities) : '', guests: next.guests || '', pets: next.pets || '', children: next.children || '' })
    apply(next, false)
  }
  const detailQuery = params.get('check_in') && params.get('check_out')
    ? `?check_in=${params.get('check_in')}&check_out=${params.get('check_out')}&guests=${params.get('guests') || 1}&children=${params.get('children') || 0}&pets=${params.get('pets') || ''}&rooms=${params.get('rooms') || 1}` : (params.get('rooms') > 1 ? `?rooms=${params.get('rooms')}` : '')
  const citiesRef = useRef(null)
  const [scrollState, setScrollState] = useState({ left: false, right: false })
  const updateScroll = () => {
    const el = citiesRef.current
    if (el) setScrollState({ left: el.scrollLeft > 4, right: el.scrollLeft + el.clientWidth < el.scrollWidth - 4 })
  }
  const scrollCities = (dir) => citiesRef.current?.scrollBy({ left: dir * citiesRef.current.clientWidth * 0.8, behavior: 'smooth' })
  useEffect(() => {
    updateScroll()
    window.addEventListener('resize', updateScroll)
    return () => window.removeEventListener('resize', updateScroll)
  }, [cities])

  return (
    <>
      {/* ================= HERO ================= */}
      <section className="relative z-20 -mt-[72px] pt-[72px]">
        <div className="pointer-events-none absolute inset-0 overflow-hidden">
          <div className="absolute -left-32 -top-32 h-[520px] w-[520px] rounded-full bg-brand-200/50 blur-3xl" />
          <div className="absolute -right-24 top-10 h-[460px] w-[460px] rounded-full bg-amber-200/50 blur-3xl" />
          <div className="absolute bottom-0 left-1/3 h-[300px] w-[600px] rounded-full bg-sky-200/40 blur-3xl" />
        </div>
        <div className="container-page relative grid items-center gap-12 pb-16 pt-10 lg:grid-cols-[1.05fr_1fr] lg:pb-24 lg:pt-16">
          <div className="animate-fade-up">
            <span className="inline-flex items-center gap-2 rounded-full border border-brand-200 bg-white/70 px-3 py-1 text-xs font-semibold text-brand-700 backdrop-blur">
              <Sparkles className="h-3.5 w-3.5" />{stats ? tr(`${stats.rooms}+ chỗ ở tại ${stats.cities} thành phố`, `${stats.rooms}+ stays in ${stats.cities} cities`) : tr('Nền tảng lưu trú dành cho bạn', 'Stays made for you')}
            </span>
            <h1 className="mt-5 text-4xl font-extrabold leading-[1.1] tracking-tight text-stone-900 sm:text-5xl lg:text-6xl">
              {tr('Ở bất cứ đâu,', 'Stay anywhere,')}<br />{tr('cũng thấy', 'and feel')} <span className="bg-gradient-to-r from-brand-600 via-pink-500 to-amber-500 bg-clip-text text-transparent">{tr('như ở nhà', 'at home')}</span>
            </h1>
            <p className="mt-5 max-w-lg text-lg leading-relaxed text-stone-600">{tr('Căn hộ, homestay, villa được chủ nhà xác thực trên khắp Việt Nam. Chọn ngày, đặt phòng và thanh toán trực tuyến chỉ trong vài phút.', 'Apartments, homestays and villas from verified hosts across Vietnam. Pick your dates, book and pay online in minutes.')}</p>


            <div className="mt-9 flex flex-wrap items-center gap-6 text-sm">
              <div className="flex items-center gap-3">
                <div className="flex -space-x-2">
                  {['bg-brand-500', 'bg-amber-500', 'bg-sky-500', 'bg-emerald-500'].map((c, i) => (
                    <span key={c} className={`flex h-9 w-9 items-center justify-center rounded-full border-2 border-white text-xs font-bold text-white ${c}`}>{'DHKL'[i]}</span>
                  ))}
                </div>
                <div><p className="flex items-center gap-1 font-bold text-stone-900"><Star className="h-4 w-4 fill-amber-400 text-amber-400" />{stats?.avg_rating || '4.8'}/5</p>
                  <p className="text-stone-500">{tr('từ', 'from')} {stats?.reviews || 0} {tr('đánh giá thật', 'real reviews')}</p></div>
              </div>
              <div className="flex items-center gap-2 text-stone-600"><ShieldCheck className="h-5 w-5 text-emerald-600" />{tr('Chủ nhà đã xác thực', 'Verified hosts')}</div>
            </div>
          </div>

          {/* collage */}
          <div className="relative hidden h-[520px] lg:block">
            {showcase[0] && <Link to={`/rooms/${showcase[0].id}`} className="absolute right-0 top-0 h-[360px] w-[78%] overflow-hidden rounded-[2rem] shadow-[var(--shadow-lift)] ring-8 ring-white">
              <img src={showcase[0].cover_image} alt="" className="h-full w-full object-cover transition duration-700 hover:scale-105" /></Link>}
            {showcase[1] && <Link to={`/rooms/${showcase[1].id}`} className="absolute bottom-0 left-0 h-[250px] w-[52%] overflow-hidden rounded-[2rem] shadow-[var(--shadow-lift)] ring-8 ring-white">
              <img src={showcase[1].cover_image} alt="" className="h-full w-full object-cover transition duration-700 hover:scale-105" /></Link>}
            {showcase[2] && <Link to={`/rooms/${showcase[2].id}`} className="absolute bottom-6 right-6 h-[170px] w-[38%] overflow-hidden rounded-[1.6rem] shadow-[var(--shadow-lift)] ring-8 ring-white">
              <img src={showcase[2].cover_image} alt="" className="h-full w-full object-cover transition duration-700 hover:scale-105" /></Link>}
            {showcase[0] && (
              <div className="absolute left-4 top-16 animate-float rounded-2xl bg-white/95 p-3 pr-5 shadow-[var(--shadow-lift)] backdrop-blur">
                <p className="text-xs text-stone-500">{tr('Được yêu thích nhất', 'Guest favourite')}</p>
                <p className="max-w-[180px] truncate text-sm font-bold">{showcase[0].title}</p>
                <p className="mt-1 flex items-center gap-1 text-xs"><Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" /><b>{showcase[0].avg_rating?.toFixed(1)}</b> · {formatVND(showcase[0].price_per_night)}{tr('/đêm', '/night')}</p>
              </div>
            )}
            <div className="absolute bottom-[200px] right-[44%] animate-float rounded-2xl bg-stone-900 p-3 pr-4 text-white shadow-[var(--shadow-lift)] [animation-delay:1.2s]">
              <p className="flex items-center gap-2 text-sm font-semibold"><span className="flex h-8 w-8 items-center justify-center rounded-full bg-emerald-500"><CreditCard className="h-4 w-4" /></span>{tr('Chuyển khoản VietQR', 'VietQR bank transfer')}</p>
              <p className="mt-0.5 pl-10 text-xs text-stone-300">{tr('An toàn · Xác nhận tức thì', 'Secure · Instant confirmation')}</p>
            </div>
          </div>
        </div>
        <div className="container-page relative -mt-6 pb-14 lg:-mt-10">
        <form onSubmit={(e) => { e.preventDefault(); apply(form) }}
          className="relative z-30 rounded-3xl border border-stone-200 bg-white p-2 shadow-[var(--shadow-lift)] md:rounded-full">
          <div className="grid gap-1 md:grid-cols-[1.4fr_2fr_1fr_auto] md:items-center">
            <label className="flex items-center gap-3 rounded-full px-4 py-2.5 transition hover:bg-stone-100">
              <MapPin className="h-5 w-5 shrink-0 text-brand-600" />
              <div className="min-w-0 flex-1"><span className="block text-[11px] font-bold uppercase tracking-wide text-stone-900">{tr('Địa điểm', 'Where')}</span>
                <input list="cities" className="w-full bg-transparent text-sm outline-none placeholder:text-stone-400" placeholder={tr('Bạn muốn đi đâu?', 'Where are you going?')} value={form.location || ''} onChange={set('location')} />
                <datalist id="cities">{CITIES.map((c) => <option key={c} value={c} />)}</datalist></div>
            </label>
            <DateRangePopover
              value={form.check_in ? { from: parseISO(form.check_in), to: form.check_out ? parseISO(form.check_out) : undefined } : undefined}
              onChange={(r) => setForm((f) => ({ ...f, check_in: r?.from ? toISO(r.from) : '', check_out: r?.to ? toISO(r.to) : '' }))}
              popoverClass="inset-x-0 md:right-auto md:left-0 md:w-max"
              renderTrigger={({ openAt, from, to, active }) => (
                <div className="grid grid-cols-2 md:border-l md:border-stone-200">
                  {[['from', tr('Nhận phòng', 'Check-in'), from], ['to', tr('Trả phòng', 'Check-out'), to]].map(([k, label, d]) => (
                    <button key={k} type="button" onClick={() => openAt(k)}
                      className={`min-w-0 rounded-full px-4 py-2.5 text-left transition hover:bg-stone-100 ${active === k ? 'bg-stone-100 ring-2 ring-stone-900' : ''} ${k === 'to' ? 'border-l border-stone-200' : ''}`}>
                      <span className="block text-[11px] font-bold uppercase tracking-wide text-stone-900">{label}</span>
                      <span className={`block truncate text-sm ${d ? 'text-stone-900' : 'text-stone-400'}`}>{d ? formatDate(d) : tr('Thêm ngày', 'Add dates')}</span>
                    </button>
                  ))}
                </div>
              )} />
            <GuestPicker form={form} setForm={setForm} />
            <button className="btn-primary h-14 rounded-full px-8 text-base" aria-label={tr('Tìm kiếm', 'Search')}>
              <Search className="h-5 w-5" /><span>{tr('Tìm kiếm', 'Search')}</span>
            </button>
          </div>
        </form>
        </div>
      </section>

      {/* ================= ĐIỂM ĐẾN ================= */}
      {cities.length > 0 && (
        <section className="container-page">
          <div className="mb-6 flex items-end justify-between">
            <div><p className="text-sm font-semibold uppercase tracking-wider text-brand-600">{tr('Điểm đến nổi bật', 'Popular destinations')}</p>
              <h2 className="mt-1 text-2xl font-bold text-stone-900 sm:text-3xl">{tr('Bạn muốn đi đâu tiếp theo?', 'Where to next?')}</h2></div>
            <div className="hidden gap-2 sm:flex">
              <button type="button" aria-label={tr('Xem điểm đến trước', 'Previous destinations')} disabled={!scrollState.left} onClick={() => scrollCities(-1)}
                className="flex h-10 w-10 items-center justify-center rounded-full border border-stone-300 bg-white transition hover:border-stone-900 hover:shadow disabled:cursor-default disabled:opacity-30 disabled:hover:border-stone-300 disabled:hover:shadow-none"><ChevronLeft className="h-5 w-5" /></button>
              <button type="button" aria-label={tr('Xem điểm đến tiếp theo', 'Next destinations')} disabled={!scrollState.right} onClick={() => scrollCities(1)}
                className="flex h-10 w-10 items-center justify-center rounded-full border border-stone-300 bg-white transition hover:border-stone-900 hover:shadow disabled:cursor-default disabled:opacity-30 disabled:hover:border-stone-300 disabled:hover:shadow-none"><ChevronRight className="h-5 w-5" /></button>
            </div>
          </div>
          <div ref={citiesRef} onScroll={updateScroll} className="no-scrollbar -mx-4 flex snap-x scroll-smooth gap-4 overflow-x-auto px-4 pb-2">
            {cities.map((c) => (
              <button key={c.city} onClick={() => { setForm({ ...form, location: c.city }); apply({ location: c.city }) }}
                className="group relative h-56 w-48 shrink-0 snap-start overflow-hidden rounded-3xl text-left shadow-sm sm:w-56">
                {c.image && <img src={c.image} alt={c.city} className="absolute inset-0 h-full w-full object-cover transition duration-700 group-hover:scale-110" />}
                <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/10 to-transparent" />
                <div className="absolute bottom-0 p-4 text-white">
                  <p className="text-lg font-bold">{c.city}</p>
                  <p className="text-xs text-white/80">{c.count} {tr('chỗ ở · từ', 'stays · from')} {formatCompact(c.min_price)}đ</p>
                </div>
                <span className="absolute right-3 top-3 rounded-full bg-white/20 p-1.5 opacity-0 backdrop-blur transition group-hover:opacity-100"><ArrowRight className="h-4 w-4 text-white" /></span>
              </button>
            ))}
          </div>
        </section>
      )}

      {/* ================= DANH SÁCH ================= */}
      <section ref={resultsRef} className="container-page scroll-mt-20 pt-14">
        <div className="sticky top-[72px] z-30 -mx-4 mb-6 border-b border-stone-200/70 bg-[#fbfaf8]/90 px-4 backdrop-blur-xl">
          <div className="flex items-center gap-4">
            <div className="no-scrollbar flex flex-1 gap-6 overflow-x-auto">
              {CATEGORIES.map((c) => (
                <button key={c.key} onClick={() => pickCategory(c)}
                  className={`flex shrink-0 flex-col items-center gap-1.5 border-b-2 py-3 text-xs font-medium transition ${activeCategory === c.key ? 'border-stone-900 text-stone-900' : 'border-transparent text-stone-500 hover:border-stone-300 hover:text-stone-800'}`}>
                  <c.icon className="h-6 w-6" strokeWidth={1.6} />{c.label}
                </button>
              ))}
            </div>
            <button className="btn-outline shrink-0 rounded-xl" onClick={() => setShowFilter(true)}>
              <SlidersHorizontal className="h-4 w-4" />{tr('Bộ lọc', 'Filters')}{activeFilters > 0 && <span className="rounded-full bg-stone-900 px-1.5 text-xs text-white">{activeFilters}</span>}
            </button>
          </div>
        </div>

        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-2xl font-bold text-stone-900">{hasQuery ? tr('Kết quả tìm kiếm', 'Search results') : tr('Chỗ ở dành cho bạn', 'Stays for you')}</h2>
            <p className="text-sm text-stone-500">{data ? tr(`${data.count} chỗ ở phù hợp`, `${data.count} matching stays`) : tr('Đang tải...', 'Loading...')}{params.get('location') && tr(` tại “${params.get('location')}”`, ` in “${params.get('location')}”`)}</p>
          </div>
          <div className="flex gap-2">
            <select className="input w-auto rounded-xl" value={params.get('ordering') || ''} onChange={(e) => apply({ ...Object.fromEntries(params), ordering: e.target.value }, false)}>
              <option value="">{tr('Mới nhất', 'Newest')}</option>
              <option value="price_per_night">{tr('Giá thấp → cao', 'Price low → high')}</option>
              <option value="-price_per_night">{tr('Giá cao → thấp', 'Price high → low')}</option>
              <option value="-avg_rating">{tr('Đánh giá cao nhất', 'Top rated')}</option>
            </select>
            {hasQuery && <button className="btn-ghost" onClick={() => { setForm({}); setParams({}) }}><X className="h-4 w-4" />{tr('Xóa lọc', 'Clear filters')}</button>}
          </div>
        </div>

        {loading && !data ? (
          <div className="grid gap-x-6 gap-y-10 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {Array.from({ length: 8 }, (_, i) => (
              <div key={i} className="animate-pulse"><div className="aspect-[4/3.4] rounded-2xl bg-stone-200" /><div className="mt-3 h-4 w-3/4 rounded bg-stone-200" /><div className="mt-2 h-3 w-1/2 rounded bg-stone-200" /></div>
            ))}
          </div>
        ) : data?.results?.length ? (
          <>
            <div className={`grid gap-x-6 gap-y-10 transition-opacity sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 ${loading ? 'pointer-events-none opacity-50' : ''}`}>
              {data.results.map((r, i) => <RoomCard key={r.id} room={r} query={detailQuery} index={i} />)}
            </div>
            <Pagination page={page} count={data.count} onChange={(p) => {
              // đổi trang: giữ danh sách cũ trong lúc tải và cuộn mượt về đầu danh sách (không nhảy lên đầu trang)
              setParams({ ...Object.fromEntries(params), page: p }, { preventScrollReset: true })
              resultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
            }} />
          </>
        ) : <EmptyState icon={Search} title={tr('Không tìm thấy chỗ ở phù hợp', 'No matching stays found')}>{tr('Hãy thử đổi địa điểm, ngày hoặc bỏ bớt bộ lọc.', 'Try another destination, dates or fewer filters.')}</EmptyState>}
      </section>

      {/* ================= VÌ SAO CHỌN ================= */}
      <section className="container-page pt-24">
        <div className="mx-auto max-w-2xl text-center">
          <p className="text-sm font-semibold uppercase tracking-wider text-brand-600">{tr('Vì sao chọn StayHub', 'Why StayHub')}</p>
          <h2 className="mt-2 text-3xl font-bold text-stone-900">{tr('Đặt phòng an tâm từ đầu đến cuối', 'Book with peace of mind, start to finish')}</h2>
        </div>
        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { icon: CalendarDays, title: tr('Đặt là có phòng', 'Instant booking'), text: tr('Không cần chờ duyệt: còn phòng trống là giữ chỗ ngay, không bao giờ đặt trùng.', 'No waiting for approval: if a room is free it is held instantly, never double-booked.'), c: 'from-sky-500 to-indigo-500' },
            { icon: CreditCard, title: tr('Nhiều cách thanh toán', 'Flexible payment'), text: tr('Chuyển khoản bằng mã VietQR, VNPay hoặc trả tiền khi đến nơi – tùy chủ nhà cho phép.', 'VietQR bank transfer, VNPay or pay at the property – as the host allows.'), c: 'from-emerald-500 to-teal-500' },
            { icon: BadgeCheck, title: tr('Chủ nhà xác thực', 'Verified hosts'), text: tr('Mọi phòng đều được quản trị viên kiểm duyệt trước khi hiển thị.', 'Every listing is reviewed by an admin before it goes live.'), c: 'from-amber-500 to-orange-500' },
            { icon: MessageSquareHeart, title: tr('Đánh giá thật', 'Real reviews'), text: tr('Chỉ khách đã ở xong mới được đánh giá – minh bạch tuyệt đối.', 'Only guests who completed a stay can review – fully transparent.'), c: 'from-brand-500 to-pink-500' },
          ].map((f) => (
            <div key={f.title} className="card group p-6 transition duration-300 hover:-translate-y-1 hover:shadow-[var(--shadow-lift)]">
              <span className={`flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br ${f.c} text-white shadow-lg`}><f.icon className="h-6 w-6" /></span>
              <h3 className="mt-5 font-bold text-stone-900">{f.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-stone-500">{f.text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ================= CTA CHỦ NHÀ ================= */}
      <section className="container-page pt-20">
        <div className="relative overflow-hidden rounded-[2rem] bg-stone-900 px-8 py-12 text-white sm:px-14">
          <div className="absolute -right-20 -top-20 h-80 w-80 rounded-full bg-brand-600/40 blur-3xl" />
          <div className="absolute -bottom-24 left-1/3 h-72 w-72 rounded-full bg-amber-500/20 blur-3xl" />
          <div className="relative grid items-center gap-8 md:grid-cols-[1.4fr_1fr]">
            <div>
              <h2 className="text-3xl font-bold leading-tight sm:text-4xl">{tr('Có phòng trống?', 'Have a spare room?')} <br />{tr('Biến nó thành thu nhập.', 'Turn it into income.')}</h2>
              <p className="mt-4 max-w-lg text-stone-300">{tr('Đăng phòng miễn phí, chia loại phòng đơn – đôi – gia đình, nhận thông báo đơn mới, xếp phòng cho khách và xem doanh thu theo tháng.', 'List for free, set up single – double – family room types, get notified of new bookings, assign rooms and track monthly revenue.')}</p>
              <div className="mt-6 flex flex-wrap gap-3">
                <Link to="/register" className="btn-primary rounded-full px-6 py-3">{tr('Trở thành chủ nhà', 'Become a host')} <ArrowRight className="h-4 w-4" /></Link>
                <Link to="/login" className="btn rounded-full border border-white/20 px-6 py-3 text-white hover:bg-white/10">{tr('Đăng nhập', 'Log in')}</Link>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              {[[stats?.hosts ?? '—', tr('Chủ nhà', 'Hosts')], [stats?.rooms ?? '—', tr('Chỗ ở', 'Stays')], [stats?.cities ?? '—', tr('Thành phố', 'Cities')], [stats?.reviews ?? '—', tr('Đánh giá', 'Reviews')]].map(([v, l]) => (
                <div key={l} className="rounded-2xl border border-white/10 bg-white/5 p-5 backdrop-blur">
                  <p className="text-3xl font-extrabold">{v}</p><p className="text-sm text-stone-400">{l}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <Modal open={showFilter} onClose={() => setShowFilter(false)} title={tr('Bộ lọc', 'Filters')} wide
        footer={<>
          <button className="btn-ghost" onClick={() => setForm({ ...form, ...Object.fromEntries(FILTER_KEYS.map((k) => [k, ''])) })}>{tr('Xóa tất cả', 'Clear all')}</button>
          <button className="btn-dark" onClick={() => { apply(form); setShowFilter(false) }}>{tr('Hiển thị kết quả', 'Show results')}</button>
        </>}>
        <div className="space-y-7">
          <div>
            <p className="mb-3 font-semibold">{tr('Khoảng giá mỗi đêm (VND)', 'Price per night (VND)')}</p>
            <div className="grid grid-cols-2 gap-3">
              <input className="input" type="number" placeholder={tr('Tối thiểu', 'Minimum')} value={form.min_price || ''} onChange={set('min_price')} />
              <input className="input" type="number" placeholder={tr('Tối đa', 'Maximum')} value={form.max_price || ''} onChange={set('max_price')} />
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              {[[0, 500000], [500000, 1000000], [1000000, 2000000], [2000000, '']].map(([a, b]) => (
                <button key={a} type="button" onClick={() => setForm({ ...form, min_price: a || '', max_price: b })}
                  className="rounded-full border border-stone-300 px-3 py-1 text-xs hover:border-stone-900">{b ? `${formatCompact(a)} – ${formatCompact(b)}` : tr(`Trên ${formatCompact(a)}`, `Over ${formatCompact(a)}`)}</button>
              ))}
            </div>
          </div>
          <div>
            <p className="mb-3 font-semibold">{tr('Loại chỗ ở', 'Type of place')}</p>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              {[{ value: '', label: tr('Tất cả', 'All') }, ...ROOM_TYPES].map((t) => (
                <button key={t.value} type="button" onClick={() => setForm({ ...form, room_type: t.value })}
                  className={`rounded-xl border px-4 py-3 text-sm font-medium transition ${(form.room_type || '') === t.value ? 'border-stone-900 bg-stone-900 text-white' : 'border-stone-300 hover:border-stone-900'}`}>{t.label}</button>
              ))}
            </div>
          </div>
          <div>
            <p className="mb-3 font-semibold">{tr('Khách đi cùng', 'Travelling with')}</p>
            <div className="grid gap-2 sm:grid-cols-2">
              <button type="button" onClick={() => setForm({ ...form, children: form.children ? '' : '1' })}
                className={`flex items-center gap-2 rounded-xl border px-4 py-3 text-sm font-medium transition ${form.children ? 'border-stone-900 bg-stone-900 text-white' : 'border-stone-300 hover:border-stone-900'}`}><Baby className="h-4 w-4" />{tr('Có trẻ em dưới 17 tuổi', 'Children under 17')}</button>
              <button type="button" onClick={() => setForm({ ...form, pets: form.pets ? '' : 'true' })}
                className={`flex items-center gap-2 rounded-xl border px-4 py-3 text-sm font-medium transition ${form.pets ? 'border-stone-900 bg-stone-900 text-white' : 'border-stone-300 hover:border-stone-900'}`}><PawPrint className="h-4 w-4" />{tr('Mang theo thú cưng', 'Bringing pets')}</button>
            </div>
          </div>
          <div>
            <p className="mb-3 font-semibold">{tr('Số phòng ngủ tối thiểu', 'Minimum bedrooms')}</p>
            <div className="flex gap-2">
              {['', '1', '2', '3', '4'].map((n) => (
                <button key={n} type="button" onClick={() => setForm({ ...form, bedrooms: n })}
                  className={`h-10 min-w-14 rounded-full border px-4 text-sm font-medium ${(form.bedrooms || '') === n ? 'border-stone-900 bg-stone-900 text-white' : 'border-stone-300'}`}>{n || tr('Bất kỳ', 'Any')}{n && '+'}</button>
              ))}
            </div>
          </div>
          <div>
            <p className="mb-3 font-semibold">{tr('Tiện ích', 'Amenities')}</p>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              {amenities.map((a) => (
                <label key={a.id} className={`flex cursor-pointer items-center gap-2.5 rounded-xl border px-3 py-2.5 text-sm transition ${selectedAmenities.includes(String(a.id)) ? 'border-stone-900 bg-stone-50 font-medium' : 'border-stone-200 hover:border-stone-400'}`}>
                  <input type="checkbox" className="hidden" checked={selectedAmenities.includes(String(a.id))} onChange={() => toggleAmenity(a.id)} />
                  <AmenityIcon name={a.icon} className="h-4 w-4" />{a.name}
                </label>
              ))}
            </div>
          </div>
        </div>
      </Modal>
    </>
  )
}

/** Chọn số khách trên thanh tìm kiếm: người lớn, trẻ em dưới 17 tuổi, thú cưng. */
function GuestPicker({ form, setForm }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  useEffect(() => {
    const close = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false)
    // đóng khi bấm ra ngoài (dùng 'click' để nút “Tìm kiếm” vẫn nhận trọn cú bấm)
    document.addEventListener('click', close)
    return () => document.removeEventListener('click', close)
  }, [])
  const children = Number(form.children || 0)
  const adults = Math.max(1, Number(form.guests || 1) - children)
  const update = (a, c, pets = form.pets) => setForm({ ...form, guests: String(a + c), children: c ? String(c) : '', pets })
  const rooms = Math.max(1, Number(form.rooms || 1))
  const summary = form.guests || rooms > 1
    ? [rooms > 1 ? tr(`${rooms} phòng`, `${rooms} rooms`) : '', tr(`${adults} người lớn`, `${adults} adult${adults > 1 ? 's' : ''}`), children ? tr(`${children} trẻ em`, `${children} child${children > 1 ? 'ren' : ''}`) : '', form.pets ? tr('thú cưng', 'pets') : ''].filter(Boolean).join(', ')
    : ''
  return (
    <div className="relative" ref={ref}>
      <button type="button" onClick={() => setOpen(!open)} className="flex w-full items-center gap-3 rounded-full px-4 py-2.5 text-left transition hover:bg-stone-100 md:border-l md:border-stone-200">
        <div className="min-w-0 flex-1"><span className="block text-[11px] font-bold uppercase tracking-wide text-stone-900">{tr('Khách', 'Guests')}</span>
          <span className={`block truncate text-sm ${summary ? 'text-stone-900' : 'text-stone-400'}`}>{summary || tr('Thêm khách', 'Add guests')}</span></div>
      </button>
      {open && (
        <div className="absolute inset-x-0 top-full z-50 mt-3 divide-y md:left-auto md:w-80 divide-stone-100 rounded-3xl border border-stone-200 bg-white px-5 py-2 shadow-[var(--shadow-lift)]">
          <CountRow label={tr('Số phòng', 'Rooms')} hint={tr('Cùng một loại phòng', 'Of the same room type')} value={rooms} min={1} max={10} onChange={(v) => setForm({ ...form, guests: String(Math.max(adults + children, v)), rooms: v > 1 ? String(v) : '' })} />
          <CountRow label={tr('Người lớn', 'Adults')} hint={tr('Từ 17 tuổi trở lên', 'Age 17 or above')} value={adults} min={1} onChange={(v) => update(v, children)} />
          <CountRow label={tr('Trẻ em', 'Children')} hint={tr('Dưới 17 tuổi', 'Under 17')} value={children} min={0} onChange={(v) => update(adults, v)} />
          <label className="flex cursor-pointer items-center justify-between py-3">
            <span><span className="flex items-center gap-1.5 font-medium"><PawPrint className="h-4 w-4" />{tr('Thú cưng', 'Pets')}</span><span className="text-xs text-stone-500">{tr('Chỉ hiện chỗ ở cho phép thú cưng', 'Only show pet-friendly stays')}</span></span>
            <input type="checkbox" className="h-5 w-5 accent-brand-600" checked={!!form.pets} onChange={(e) => update(adults, children, e.target.checked ? 'true' : '')} />
          </label>
        </div>
      )}
    </div>
  )
}

function CountRow({ label, hint, value, min, max = 99, onChange }) {
  return (
    <div className="flex items-center justify-between py-3">
      <span><span className="block font-medium">{label}</span><span className="text-xs text-stone-500">{hint}</span></span>
      <span className="flex items-center gap-3">
        <button type="button" aria-label={tr(`Giảm ${label}`, `Decrease ${label}`)} disabled={value <= min} onClick={() => onChange(value - 1)} className="flex h-8 w-8 items-center justify-center rounded-full border border-stone-300 disabled:opacity-30"><Minus className="h-4 w-4" /></button>
        <span className="w-4 text-center">{value}</span>
        <button type="button" aria-label={tr(`Tăng ${label}`, `Increase ${label}`)} disabled={value >= max} onClick={() => onChange(value + 1)} className="flex h-8 w-8 items-center justify-center rounded-full border disabled:opacity-30 border-stone-300"><Plus className="h-4 w-4" /></button>
      </span>
    </div>
  )
}
