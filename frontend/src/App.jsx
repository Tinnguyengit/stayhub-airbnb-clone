import { useEffect, useRef } from 'react'
import { Route, Routes, useLocation, useNavigationType } from 'react-router-dom'
import { BarChart3, Building2, CalendarCheck, LayoutDashboard, MessageSquare, ShieldCheck, Users, Wallet } from 'lucide-react'
import MainLayout from './layouts/MainLayout'
import DashboardLayout from './layouts/DashboardLayout'
import ProtectedRoute from './components/ProtectedRoute'
import Home from './pages/Home'
import RoomDetail from './pages/RoomDetail'
import Login from './pages/Login'
import Register from './pages/Register'
import ForgotPassword from './pages/ForgotPassword'
import Profile from './pages/Profile'
import MyBookings from './pages/MyBookings'
import PaymentReturn from './pages/PaymentReturn'
import BankTransfer from './pages/BankTransfer'
import HostPayout from './pages/host/HostPayout'
import NotFound from './pages/NotFound'
import HostDashboard from './pages/host/HostDashboard'
import HostRooms from './pages/host/HostRooms'
import RoomForm from './pages/host/RoomForm'
import HostBookings from './pages/host/HostBookings'
import HostReviews from './pages/host/HostReviews'
import RevenueReport from './pages/host/RevenueReport'
import AdminOverview from './pages/admin/AdminOverview'
import AdminRooms from './pages/admin/AdminRooms'
import AdminUsers from './pages/admin/AdminUsers'
import AdminReviews from './pages/admin/AdminReviews'
import { tr, usePrefs } from './i18n'
import ChatWidget from './components/ChatWidget'

const HOST_MENU = [
  { to: '/host', get label() { return tr('Tổng quan', 'Overview') }, icon: LayoutDashboard, end: true },
  { to: '/host/rooms', badge: 'rooms', get label() { return tr('Phòng của tôi', 'My listings') }, icon: Building2 },
  { to: '/host/bookings', badge: 'bookings', get label() { return tr('Đơn đặt phòng', 'Bookings') }, icon: CalendarCheck },
  { to: '/host/payout', get label() { return tr('Nhận thanh toán', 'Payouts') }, icon: Wallet },
  { to: '/host/reviews', badge: 'reviews', get label() { return tr('Đánh giá', 'Reviews') }, icon: MessageSquare },
  { to: '/host/revenue', get label() { return tr('Báo cáo doanh thu', 'Revenue report') }, icon: BarChart3 },
]
const ADMIN_MENU = [
  { to: '/admin', get label() { return tr('Tổng quan', 'Overview') }, icon: LayoutDashboard, end: true },
  { to: '/admin/rooms', badge: 'admin_rooms', get label() { return tr('Kiểm duyệt phòng', 'Listing approval') }, icon: ShieldCheck },
  { to: '/admin/users', get label() { return tr('Người dùng', 'Users') }, icon: Users },
  { to: '/admin/reviews', get label() { return tr('Đánh giá', 'Reviews') }, icon: MessageSquare },
  { to: '/admin/revenue', get label() { return tr('Báo cáo doanh thu', 'Revenue report') }, icon: BarChart3 },
]

export default function App() {
  usePrefs()   // đổi ngôn ngữ / giao diện -> vẽ lại toàn bộ
  return (
    <>
    <ScrollToTop />
    <ChatWidget />
    <Routes>
      <Route element={<MainLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/rooms/:id" element={<RoomDetail />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
        <Route path="/my-bookings" element={<ProtectedRoute roles={['guest']}><MyBookings /></ProtectedRoute>} />
        <Route path="/payment/vnpay-return" element={<PaymentReturn />} />
        <Route path="/pay/bank/:id" element={<ProtectedRoute roles={['guest']}><BankTransfer /></ProtectedRoute>} />
        <Route path="*" element={<NotFound />} />
      </Route>
      <Route path="/host" element={<ProtectedRoute roles={['host']}><DashboardLayout title={tr('Chủ nhà', 'Hosts')} items={HOST_MENU} /></ProtectedRoute>}>
        <Route index element={<HostDashboard />} />
        <Route path="rooms" element={<HostRooms />} />
        <Route path="rooms/new" element={<RoomForm />} />
        <Route path="rooms/:id/edit" element={<RoomForm />} />
        <Route path="bookings" element={<HostBookings />} />
        <Route path="reviews" element={<HostReviews />} />
        <Route path="payout" element={<HostPayout />} />
        <Route path="revenue" element={<RevenueReport />} />
      </Route>
      <Route path="/admin" element={<ProtectedRoute roles={['admin']}><DashboardLayout title={tr('Quản trị', 'Admin')} items={ADMIN_MENU} /></ProtectedRoute>}>
        <Route index element={<AdminOverview />} />
        <Route path="rooms" element={<AdminRooms />} />
        <Route path="users" element={<AdminUsers />} />
        <Route path="reviews" element={<AdminReviews />} />
        <Route path="revenue" element={<RevenueReport />} />
      </Route>
    </Routes>
    </>
  )
}

/** Sang trang khác (đổi đường dẫn) thì cuộn lên đầu; chỉ đổi tham số ?page=… / bộ lọc thì giữ nguyên
 *  vị trí (trang tự cuộn tới danh sách nếu cần). Bấm Quay lại của trình duyệt thì giữ vị trí cũ. */
function ScrollToTop() {
  const { pathname } = useLocation()
  const nav = useNavigationType()
  const prev = useRef(pathname)
  useEffect(() => {
    if (prev.current === pathname) return
    prev.current = pathname
    if (nav !== 'POP') window.scrollTo({ top: 0, left: 0, behavior: 'instant' })
  }, [pathname, nav])
  return null
}
