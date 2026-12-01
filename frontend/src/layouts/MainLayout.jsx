import { Link, Outlet } from 'react-router-dom'
import { Mail, MapPin, Phone } from 'lucide-react'
import Navbar, { Logo } from './Navbar'

const COLS = [
  ['Khám phá', [['Hà Nội', '/?location=Hà Nội'], ['TP. Hồ Chí Minh', '/?location=Hồ Chí Minh'], ['Đà Nẵng', '/?location=Đà Nẵng'], ['Đà Lạt', '/?location=Đà Lạt'], ['Phú Quốc', '/?location=Phú Quốc']]],
  ['Chủ nhà', [['Đăng phòng cho thuê', '/register'], ['Quản lý cho thuê', '/host'], ['Báo cáo doanh thu', '/host/revenue']]],
  ['Hỗ trợ', [['Chính sách hủy phòng', '/'], ['Thanh toán chuyển khoản', '/'], ['Tài khoản của tôi', '/profile']]],
]

export default function MainLayout() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="flex-1"><Outlet /></main>
      <footer className="mt-20 bg-stone-950 text-stone-400">
        <div className="container-page grid gap-10 py-14 md:grid-cols-[1.4fr_1fr_1fr_1fr]">
          <div>
            <Logo light />
            <p className="mt-4 max-w-xs text-sm leading-relaxed">Nền tảng kết nối chủ nhà và khách thuê – đặt phòng theo lịch, thanh toán an toàn, đánh giá minh bạch.</p>
            <div className="mt-5 space-y-2 text-sm">
              <p className="flex items-center gap-2"><MapPin className="h-4 w-4" />Đại học Bình Dương</p>
              <p className="flex items-center gap-2"><Phone className="h-4 w-4" />1900 0000</p>
              <p className="flex items-center gap-2"><Mail className="h-4 w-4" />hotro@stayhub.vn</p>
            </div>
          </div>
          {COLS.map(([title, links]) => (
            <div key={title}>
              <p className="mb-4 text-sm font-semibold uppercase tracking-wider text-white">{title}</p>
              <ul className="space-y-2.5 text-sm">
                {links.map(([l, to]) => <li key={l}><Link to={to} className="transition hover:text-white">{l}</Link></li>)}
              </ul>
            </div>
          ))}
        </div>
        <div className="border-t border-white/10">
          <div className="container-page flex flex-col justify-between gap-2 py-5 text-xs sm:flex-row">
            <span>© 2026 StayHub · Tiểu luận HTTT21 – Nhóm 17 · Khoa CNTT, Robot và Trí tuệ nhân tạo</span>
            <span>Django REST · JWT · ReactJS · SQL Server · VNPay</span>
          </div>
        </div>
      </footer>
    </div>
  )
}
