import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ChevronLeft, ChevronRight, Heart, Star } from 'lucide-react'
import useFavorites from '../hooks/useFavorites'
import { formatVND, roomTypeLabel } from '../utils/format'
import { tr } from '../i18n'

export default function RoomCard({ room, query = '', index = 0 }) {
  const images = room.images?.length ? room.images : [room.cover_image].filter(Boolean)
  const [i, setI] = useState(0)
  const fav = useFavorites()
  const loved = fav.has(room.id)
  const superb = room.avg_rating >= 4.8 && room.review_count >= 3
  const track = useRef(null)
  const paused = useRef(false)          // đang chạm vào ảnh (điện thoại)
  const hovered = useRef(false)         // chuột đang nằm trên ảnh (máy tính)
  const idle = useRef(0)                // thời điểm người dùng tự lướt gần nhất

  const scrollTo = (k, smooth = true) => {
    const el = track.current
    if (el) el.scrollTo({ left: k * el.clientWidth, behavior: smooth ? 'smooth' : 'auto' })
  }
  const go = (e, d) => {
    e.preventDefault(); e.stopPropagation()
    idle.current = Date.now()
    scrollTo((i + d + images.length) % images.length)
  }
  const onScroll = () => {
    const el = track.current
    if (el) setI(Math.round(el.scrollLeft / el.clientWidth))
  }

  // Tự động chuyển ảnh:
  //  - Máy tính (có chuột): chỉ trượt khi người dùng rê chuột vào ảnh, mỗi ~1,8 giây.
  //  - Điện thoại / máy tính bảng: tự trượt mỗi ~4 giây khi thẻ đang hiện trên màn hình (dừng khi đang chạm).
  useEffect(() => {
    const el = track.current
    if (!el || images.length < 2) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    if (window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
      const t = setInterval(() => {
        if (!hovered.current || Date.now() - idle.current < 1500 || document.hidden) return
        const cur = Math.round(el.scrollLeft / el.clientWidth)
        scrollTo((cur + 1) % images.length)
      }, 1800)
      return () => clearInterval(t)
    }
    let visible = false
    const io = new IntersectionObserver(([en]) => { visible = en.isIntersecting && en.intersectionRatio > 0.6 }, { threshold: [0, 0.6, 1] })
    io.observe(el)
    const t = setInterval(() => {
      if (!visible || paused.current || Date.now() - idle.current < 6000 || document.hidden) return
      const cur = Math.round(el.scrollLeft / el.clientWidth)
      scrollTo((cur + 1) % images.length)
    }, 4000 + (index % 4) * 450)
    return () => { clearInterval(t); io.disconnect() }
  }, [images.length, index])

  return (
    <Link to={`/rooms/${room.id}${query}`} className="group block animate-fade-up" style={{ animationDelay: `${index * 50}ms` }}>
      <div onPointerEnter={(e) => { if (e.pointerType === 'mouse') { hovered.current = true; idle.current = Date.now() - 1000 } }}
        onPointerLeave={(e) => { if (e.pointerType === 'mouse') hovered.current = false }}
        className="relative aspect-[4/3.4] overflow-hidden rounded-2xl bg-stone-100 shadow-sm transition duration-300 group-hover:shadow-[var(--shadow-lift)]">
        {images.length ? (
          <div ref={track} onScroll={onScroll}
            onTouchStart={() => { paused.current = true; idle.current = Date.now() }} onTouchEnd={() => { paused.current = false; idle.current = Date.now() }}
            className="no-scrollbar flex h-full snap-x snap-mandatory overflow-x-auto overscroll-x-contain">
            {images.map((src, k) => (
              <img key={src} src={src} alt={k === 0 ? room.title : ''} loading={k === 0 ? 'eager' : 'lazy'} draggable={false}
                className="h-full w-full shrink-0 snap-center snap-always object-cover transition duration-500 group-hover:scale-[1.02]" />
            ))}
          </div>
        ) : <div className="flex h-full items-center justify-center text-stone-400">{tr('Chưa có ảnh', 'No photos yet')}</div>}
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-1/3 bg-gradient-to-t from-black/35 to-transparent" />

        {superb && (
          <span className="absolute left-3 top-3 rounded-full bg-white/95 px-2.5 py-1 text-xs font-semibold text-stone-900 shadow">
            {tr('✨ Được khách yêu thích', '✨ Guest favourite')}
          </span>
        )}
        <button aria-label={tr('Yêu thích', 'Favourite')} onClick={(e) => { e.preventDefault(); e.stopPropagation(); fav.toggle(room.id) }}
          className="absolute right-3 top-3 rounded-full p-1.5 transition hover:scale-110">
          <Heart className={`h-6 w-6 drop-shadow ${loved ? 'fill-brand-600 text-brand-600' : 'fill-black/30 text-white'}`} strokeWidth={2} />
        </button>

        {images.length > 1 && <>
          <button onClick={(e) => go(e, -1)} aria-label={tr('Ảnh trước', 'Previous photo')}
            className="absolute left-2 top-1/2 -translate-y-1/2 rounded-full bg-white/90 p-1.5 opacity-0 shadow transition group-hover:opacity-100 hover:scale-105"><ChevronLeft className="h-4 w-4" /></button>
          <button onClick={(e) => go(e, 1)} aria-label={tr('Ảnh sau', 'Next photo')}
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded-full bg-white/90 p-1.5 opacity-0 shadow transition group-hover:opacity-100 hover:scale-105"><ChevronRight className="h-4 w-4" /></button>
          <div className="pointer-events-none absolute bottom-3 left-1/2 flex -translate-x-1/2 gap-1.5">
            {images.map((_, k) => <span key={k} className={`h-1.5 rounded-full bg-white transition-all ${k === i ? 'w-4' : 'w-1.5 opacity-60'}`} />)}
          </div>
        </>}
      </div>
      <div className="mt-3 flex items-start justify-between gap-2">
        <div className="min-w-0">
          <h3 className="truncate font-semibold text-stone-900">{room.title}</h3>
          <p className="truncate text-sm text-stone-500">{room.city} · {roomTypeLabel(room.room_type)}</p>
          <p className="truncate text-sm text-stone-500">{room.max_guests} {tr('khách ·', 'guests ·')} {room.bedrooms} {tr('phòng ngủ ·', 'bedrooms ·')} {room.bathrooms} {tr('phòng tắm', 'bathrooms')}</p>
        </div>
        {room.avg_rating != null && (
          <span className="flex shrink-0 items-center gap-1 text-sm font-medium">
            <Star className="h-3.5 w-3.5 fill-stone-900" />{room.avg_rating.toFixed(2)}
          </span>
        )}
      </div>
      <p className="mt-1 text-[15px]"><span className="font-bold text-stone-900">{formatVND(room.price_per_night)}</span> <span className="text-stone-500">{tr('/ đêm', '/ night')}</span></p>
    </Link>
  )
}
