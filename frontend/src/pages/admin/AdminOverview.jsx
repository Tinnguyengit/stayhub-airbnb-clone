import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Building2, CalendarCheck, Clock, Star, Wallet } from 'lucide-react'
import { adminApi, reportApi } from '../../api/services'
import { PageLoader, StatCard } from '../../components/ui'
import { formatCompact, formatVND } from '../../utils/format'

export default function AdminOverview() {
  const [s, setS] = useState(null)
  const [m, setM] = useState(null)
  const [pendingRooms, setPendingRooms] = useState(0)
  const [users, setUsers] = useState(0)
  const year = new Date().getFullYear()
  useEffect(() => {
    reportApi.summary().then(setS)
    reportApi.monthly({ year }).then(setM)
    adminApi.rooms({ status: 'pending' }).then((d) => setPendingRooms(d.count))
    adminApi.users({}).then((d) => setUsers(d.count))
  }, [year])
  if (!s || !m) return <PageLoader />
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Tổng quan hệ thống</h1>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard icon={Wallet} label="Tổng doanh thu" value={formatVND(s.total_revenue)} hint={`Tháng này: ${formatVND(s.month_revenue)}`} />
        <StatCard icon={CalendarCheck} label="Tổng đơn đặt phòng" value={s.total_bookings} hint={`${s.pending_bookings} đơn chờ xác nhận`} />
        <StatCard icon={Building2} label="Tổng số phòng" value={s.total_rooms} hint={`${pendingRooms} phòng chờ duyệt`} />
        <StatCard icon={Star} label="Người dùng" value={users} hint={`Điểm đánh giá TB ${s.avg_rating}`} />
      </div>
      <div className="card min-w-0 p-5">
        <h2 className="mb-4 flex items-center gap-2 font-semibold"><Clock className="h-4 w-4" />Doanh thu toàn hệ thống {year}</h2>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={m.months}>
            <defs><linearGradient id="gradRev" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#f43f5e" /><stop offset="100%" stopColor="#db2777" stopOpacity={0.7} /></linearGradient></defs>
              <CartesianGrid vertical={false} stroke="#eee" strokeDasharray="4 4" />
            <XAxis dataKey="label" tickLine={false} axisLine={false} fontSize={12} />
            <YAxis tickFormatter={formatCompact} tickLine={false} axisLine={false} fontSize={12} width={50} />
            <Tooltip formatter={(v) => formatVND(v)} />
            <Bar dataKey="revenue" name="Doanh thu" fill="url(#gradRev)" radius={[8, 8, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
