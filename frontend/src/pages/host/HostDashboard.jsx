import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Building2, CalendarClock, Clock, Star, Wallet } from 'lucide-react'
import { hostApi, reportApi } from '../../api/services'
import { PageLoader, StatCard } from '../../components/ui'
import { formatCompact, formatDate, formatVND } from '../../utils/format'
import { useAuth } from '../../context/AuthContext'

export default function HostDashboard() {
  const { user } = useAuth()
  const [summary, setSummary] = useState(null)
  const [monthly, setMonthly] = useState(null)
  const [pending, setPending] = useState([])
  const year = new Date().getFullYear()

  useEffect(() => {
    reportApi.summary().then(setSummary)
    reportApi.monthly({ year }).then(setMonthly)
    hostApi.bookings({ needs_assign: 1, page_size: 5 }).then((d) => setPending(d.results))
  }, [year])

  if (!summary || !monthly) return <PageLoader />
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Xin chào, {user.full_name}</h1>
        <p className="text-sm text-stone-500">Tổng quan hoạt động cho thuê của bạn</p>
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard icon={Wallet} label="Doanh thu tháng này" value={formatVND(summary.month_revenue)} hint={`Tổng: ${formatVND(summary.total_revenue)}`} />
        <StatCard icon={Clock} label="Cần xếp phòng" value={summary.unassigned_bookings} hint="đơn mới chưa có số phòng" />
        <StatCard icon={CalendarClock} label="Sắp tới" value={summary.upcoming_bookings} hint="đơn đã thanh toán" />
        <StatCard icon={Building2} label="Số phòng" value={summary.total_rooms} hint={<span className="inline-flex items-center gap-1"><Star className="h-3 w-3" />Điểm TB {summary.avg_rating || '—'}</span>} />
      </div>
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[1.6fr_1fr]">
        <div className="card min-w-0 p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-semibold">Doanh thu năm {year}</h2>
            <Link to="/host/revenue" className="text-sm text-brand-600">Xem báo cáo →</Link>
          </div>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={monthly.months}>
              <defs><linearGradient id="gradRev" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#f43f5e" /><stop offset="100%" stopColor="#db2777" stopOpacity={0.7} /></linearGradient></defs>
              <CartesianGrid vertical={false} stroke="#eee" strokeDasharray="4 4" />
              <XAxis dataKey="label" tickLine={false} axisLine={false} fontSize={12} />
              <YAxis tickFormatter={formatCompact} tickLine={false} axisLine={false} fontSize={12} width={50} />
              <Tooltip formatter={(v) => formatVND(v)} labelFormatter={(l) => `Tháng ${l.slice(1)}`} />
              <Bar dataKey="revenue" name="Doanh thu" fill="url(#gradRev)" radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="card min-w-0 p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-semibold">Đơn mới cần xếp phòng</h2>
            <Link to="/host/bookings" className="text-sm text-brand-600">Tất cả →</Link>
          </div>
          {pending.length ? pending.map((b) => (
            <div key={b.id} className="flex items-center justify-between border-b border-stone-100 py-3 last:border-0">
              <div className="min-w-0">
                <p className="truncate text-sm font-medium">{b.guest.full_name}</p>
                <p className="truncate text-xs text-stone-500">{b.room.title}{b.category ? ` · ${b.category.name}` : ''} · {formatDate(b.check_in)}</p>
              </div>
              <span className="shrink-0 pl-3 text-sm font-semibold">{formatVND(b.total_price)}</span>
            </div>
          )) : <p className="text-sm text-stone-500">Mọi đơn đã được xếp phòng.</p>}
        </div>
      </div>
    </div>
  )
}
