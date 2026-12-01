import { Link, Outlet } from 'react-router-dom'
import { Mail, MapPin, Phone } from 'lucide-react'
import Navbar, { Logo } from './Navbar'
import { tr } from '../i18n'

const COLS = () => [
  [tr('Khám phá', 'Explore'), [['Hà Nội', '/?location=Hà Nội'], ['TP. Hồ Chí Minh', '/?location=Hồ Chí Minh'], ['Đà Nẵng', '/?location=Đà Nẵng'], ['Đà Lạt', '/?location=Đà Lạt'], ['Phú Quốc', '/?location=Phú Quốc']]],
  [tr('Chủ nhà', 'Hosts'), [[tr('Đăng phòng cho thuê', 'List your place'), '/register'], [tr('Quản lý cho thuê', 'Hosting'), '/host'], [tr('Báo cáo doanh thu', 'Revenue report'), '/host/revenue']]],
  [tr('Hỗ trợ', 'Support'), [[tr('Chính sách hủy phòng', 'Cancellation policy'), '/'], [tr('Thanh toán chuyển khoản', 'Bank transfer payment'), '/'], [tr('Tài khoản của tôi', 'My account'), '/profile']]],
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
            <p className="mt-4 max-w-xs text-sm leading-relaxed">{tr('Nền tảng kết nối chủ nhà và khách thuê – đặt phòng theo lịch, thanh toán an toàn, đánh giá minh bạch.', 'Connecting hosts and guests – calendar booking, secure payment, transparent reviews.')}</p>
            <div className="mt-5 space-y-2 text-sm">
              <p className="flex items-center gap-2"><MapPin className="h-4 w-4" />{tr('Đại học Bình Dương', 'Binh Duong University')}</p>
              <p className="flex items-center gap-2"><Phone className="h-4 w-4" />1900 0000</p>
              <p className="flex items-center gap-2"><Mail className="h-4 w-4" />hotro@stayhub.vn</p>
            </div>
          </div>
          {COLS().map(([title, links]) => (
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
            <span>{tr('© 2026 StayHub · Tiểu luận HTTT21 – Nhóm 17 · Khoa CNTT, Robot và Trí tuệ nhân tạo', '© 2026 StayHub · HTTT21 coursework – Group 17 · Faculty of IT, Robotics and AI')}</span>
            <span>Django REST · JWT · ReactJS · SQL Server · VNPay</span>
          </div>
        </div>
      </footer>
    </div>
  )
}
