import { useEffect } from 'react'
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

const HOST_MENU = [
  { to: '/host', label: 'Tổng quan', icon: LayoutDashboard, end: true },
  { to: '/host/rooms', label: 'Phòng của tôi', icon: Building2 },
  { to: '/host/bookings', label: 'Đơn đặt phòng', icon: CalendarCheck },
  { to: '/host/payout', label: 'Nhận thanh toán', icon: Wallet },
  { to: '/host/reviews', label: 'Đánh giá', icon: MessageSquare },
  { to: '/host/revenue', label: 'Báo cáo doanh thu', icon: BarChart3 },
]
const ADMIN_MENU = [
  { to: '/admin', label: 'Tổng quan', icon: LayoutDashboard, end: true },
  { to: '/admin/rooms', label: 'Kiểm duyệt phòng', icon: ShieldCheck },
  { to: '/admin/users', label: 'Người dùng', icon: Users },
  { to: '/admin/reviews', label: 'Đánh giá', icon: MessageSquare },
  { to: '/admin/revenue', label: 'Báo cáo doanh thu', icon: BarChart3 },
]

export default function App() {
  return (
    <>
    <ScrollToTop />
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
      <Route path="/host" element={<ProtectedRoute roles={['host']}><DashboardLayout title="Chủ nhà" items={HOST_MENU} /></ProtectedRoute>}>
        <Route index element={<HostDashboard />} />
        <Route path="rooms" element={<HostRooms />} />
        <Route path="rooms/new" element={<RoomForm />} />
        <Route path="rooms/:id/edit" element={<RoomForm />} />
        <Route path="bookings" element={<HostBookings />} />
        <Route path="reviews" element={<HostReviews />} />
        <Route path="payout" element={<HostPayout />} />
        <Route path="revenue" element={<RevenueReport />} />
      </Route>
      <Route path="/admin" element={<ProtectedRoute roles={['admin']}><DashboardLayout title="Quản trị" items={ADMIN_MENU} /></ProtectedRoute>}>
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

/** Chuyển trang thì cuộn lên đầu (giữ vị trí cũ khi bấm Quay lại của trình duyệt). */
function ScrollToTop() {
  const { pathname } = useLocation()
  const nav = useNavigationType()
  useEffect(() => {
    if (nav !== 'POP') window.scrollTo({ top: 0, left: 0, behavior: 'instant' })
  }, [pathname, nav])
  return null
}
