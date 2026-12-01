import { useEffect, useState } from 'react'
import { Bar, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Download } from 'lucide-react'
import toast from 'react-hot-toast'
import { reportApi } from '../../api/services'
import { PageLoader, StatCard } from '../../components/ui'
import { formatCompact, formatVND } from '../../utils/format'

export default function RevenueReport() {
  const now = new Date()
  const [year, setYear] = useState(now.getFullYear())
  const [month, setMonth] = useState('')
  const [monthly, setMonthly] = useState(null)
  const [byRoom, setByRoom] = useState(null)

  useEffect(() => { reportApi.monthly({ year }).then(setMonthly) }, [year])
  useEffect(() => { reportApi.byRoom({ year, month: month || undefined }).then(setByRoom) }, [year, month])

  const exportCsv = async () => {
    try {
      const res = await reportApi.exportCsv({ year, month: month || undefined })
      const url = URL.createObjectURL(res.data)
      const a = Object.assign(document.createElement('a'), { href: url, download: `doanh-thu-${year}-${month || 'ca-nam'}.csv` })
      a.click(); URL.revokeObjectURL(url)
    } catch { toast.error('Không xuất được file.') }
  }

  if (!monthly || !byRoom) return <PageLoader />
  const best = [...monthly.months].sort((a, b) => b.revenue - a.revenue)[0]
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h1 className="text-2xl font-bold">Báo cáo doanh thu</h1><p className="text-sm text-stone-500">Theo tháng và theo phòng (doanh thu = đã thanh toán − đã hoàn)</p></div>
        <select className="input w-auto" value={year} onChange={(e) => setYear(Number(e.target.value))}>
          {[0, 1, 2].map((i) => <option key={i} value={now.getFullYear() - i}>Năm {now.getFullYear() - i}</option>)}
        </select>
      </div>
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard label={`Tổng doanh thu ${year}`} value={formatVND(monthly.total_revenue)} />
        <StatCard label="Số đơn đã thanh toán" value={monthly.total_bookings} />
        <StatCard label="Tháng cao nhất" value={best?.revenue ? `Tháng ${best.month}` : '—'} hint={best?.revenue ? formatVND(best.revenue) : ''} />
      </div>
      <div className="card p-5">
        <h2 className="mb-4 font-semibold">Doanh thu theo tháng – {year}</h2>
        <ResponsiveContainer width="100%" height={300}>
          <ComposedChart data={monthly.months}>
            <defs><linearGradient id="gradRev" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#f43f5e" /><stop offset="100%" stopColor="#db2777" stopOpacity={0.7} /></linearGradient></defs>
              <CartesianGrid vertical={false} stroke="#eee" strokeDasharray="4 4" />
            <XAxis dataKey="label" tickLine={false} axisLine={false} fontSize={12} />
            <YAxis yAxisId="l" tickFormatter={formatCompact} tickLine={false} axisLine={false} fontSize={12} width={50} />
            <YAxis yAxisId="r" orientation="right" allowDecimals={false} tickLine={false} axisLine={false} fontSize={12} width={30} />
            <Tooltip formatter={(v, n) => (n === 'Doanh thu' ? formatVND(v) : v)} labelFormatter={(l) => `Tháng ${l.slice(1)}`} />
            <Legend />
            <Bar yAxisId="l" dataKey="revenue" name="Doanh thu" fill="url(#gradRev)" radius={[8, 8, 0, 0]} />
            <Line yAxisId="r" dataKey="bookings" name="Số đơn" stroke="#1f2937" strokeWidth={2} dot={{ r: 3 }} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <div className="card">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-100 p-5">
          <h2 className="font-semibold">Doanh thu theo phòng</h2>
          <div className="flex gap-2">
            <select className="input w-auto" value={month} onChange={(e) => setMonth(e.target.value)}>
              <option value="">Cả năm</option>
              {Array.from({ length: 12 }, (_, i) => <option key={i} value={i + 1}>Tháng {i + 1}</option>)}
            </select>
            <button className="btn-outline" onClick={exportCsv}><Download className="h-4 w-4" />Xuất CSV</button>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-sm">
            <thead className="bg-stone-50/80 text-left text-[11px] font-semibold uppercase tracking-wider text-stone-500">
              <tr><th className="p-3">Phòng</th><th className="p-3 text-right">Số đơn</th><th className="p-3 text-right">Số đêm</th><th className="p-3 text-right">Lấp đầy</th><th className="p-3 text-right">Điểm TB</th><th className="p-3 text-right">Doanh thu</th></tr>
            </thead>
            <tbody>
              {byRoom.rooms.map((r) => (
                <tr key={r.room_id} className="border-t border-stone-100">
                  <td className="p-3"><p className="font-medium">{r.title}</p><p className="text-xs text-stone-500">{r.city}</p></td>
                  <td className="p-3 text-right">{r.bookings}</td>
                  <td className="p-3 text-right">{r.nights}</td>
                  <td className="p-3 text-right">
                    <div className="ml-auto flex w-28 items-center gap-2"><div className="h-1.5 flex-1 rounded-full bg-stone-100"><div className="h-1.5 rounded-full bg-brand-500" style={{ width: `${r.occupancy_rate}%` }} /></div><span className="w-10 text-xs">{r.occupancy_rate}%</span></div>
                  </td>
                  <td className="p-3 text-right">{r.avg_rating ?? '—'}</td>
                  <td className="whitespace-nowrap p-3 text-right font-semibold">{formatVND(r.revenue)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot><tr className="border-t-2 border-stone-200 font-bold"><td className="p-3" colSpan={5}>Tổng cộng</td><td className="p-3 text-right">{formatVND(byRoom.total_revenue)}</td></tr></tfoot>
          </table>
        </div>
      </div>
    </div>
  )
}
