import { useEffect, useState } from 'react'
import { Quote, Star } from 'lucide-react'
import { roomApi } from '../api/services'
import { tr } from '../i18n'

/** Khung trang đăng nhập / đăng ký: form bên trái, ảnh + lời chứng thực bên phải. */
export default function AuthShell({ children }) {
  const [room, setRoom] = useState(null)
  useEffect(() => { roomApi.list({ ordering: '-avg_rating', page_size: 1 }).then((d) => setRoom(d.results[0])).catch(() => {}) }, [])
  return (
    <div className="container-page grid min-h-[calc(100vh-72px)] items-center gap-10 py-10 lg:grid-cols-2">
      <div className="mx-auto w-full max-w-md animate-fade-up">{children}</div>
      <div className="relative hidden h-[640px] overflow-hidden rounded-[2rem] lg:block">
        {room?.cover_image && <img src={room.cover_image} alt="" className="absolute inset-0 h-full w-full object-cover" />}
        <div className="absolute inset-0 bg-gradient-to-t from-stone-950/85 via-stone-900/20 to-transparent" />
        <div className="absolute inset-x-0 bottom-0 p-10 text-white">
          <Quote className="h-8 w-8 text-brand-400" />
          <p className="mt-3 text-2xl font-semibold leading-snug">{tr('“Đặt phòng chỉ mất hai phút, chủ nhà xác nhận ngay trong ngày. Kỳ nghỉ của gia đình tôi thật trọn vẹn.”', '“Booking took two minutes and the host confirmed the same day. Our family holiday was perfect.”')}</p>
          <div className="mt-6 flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-full bg-brand-600 font-bold">H</span>
            <div><p className="font-semibold">Hoàng Thu Hà</p><p className="flex items-center gap-1 text-sm text-white/70">{[0, 1, 2, 3, 4].map((i) => <Star key={i} className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />)} {tr('khách thuê tại', 'guest in')} {room?.city || 'Đà Lạt'}</p></div>
          </div>
        </div>
      </div>
    </div>
  )
}
