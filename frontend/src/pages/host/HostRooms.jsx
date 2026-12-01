import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import toast from 'react-hot-toast'
import { Building2, Eye, EyeOff, Pencil, Plus, Trash2 } from 'lucide-react'
import { hostApi } from '../../api/services'
import { errorMessage } from '../../api/client'
import { Badge, EmptyState, PageLoader } from '../../components/ui'
import { ROOM_STATUS, formatVND } from '../../utils/format'

export default function HostRooms() {
  const [data, setData] = useState(null)
  const load = useCallback(() => hostApi.rooms({ page_size: 100 }).then(setData), [])
  useEffect(() => { load() }, [load])

  const toggle = async (r) => {
    try { await hostApi.toggleVisibility(r.id); load() } catch (e) { toast.error(errorMessage(e)) }
  }
  const remove = async (r) => {
    if (!window.confirm(`Xóa phòng "${r.title}"?`)) return
    try { await hostApi.deleteRoom(r.id); toast.success('Đã xóa phòng.'); load() } catch (e) { toast.error(errorMessage(e)) }
  }

  if (!data) return <PageLoader />
  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <div><h1 className="text-2xl font-bold">Phòng của tôi</h1><p className="text-sm text-stone-500">Bạn đang quản lý {data.count} căn hộ do chính bạn đăng – căn hộ của chủ nhà khác không hiển thị tại đây.</p></div>
        <Link to="/host/rooms/new" className="btn-primary"><Plus className="h-4 w-4" />Thêm phòng</Link>
      </div>
      {!data.results.length ? <EmptyState icon={Building2} title="Bạn chưa đăng phòng nào"><Link className="text-brand-600" to="/host/rooms/new">Đăng phòng đầu tiên</Link></EmptyState> : (
        <div className="card overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-stone-50/80 text-left text-[11px] font-semibold uppercase tracking-wider text-stone-500">
              <tr><th className="p-3">Phòng</th><th className="p-3">Giá / đêm</th><th className="p-3">Đánh giá</th><th className="p-3">Trạng thái</th><th className="p-3 text-right">Thao tác</th></tr>
            </thead>
            <tbody>
              {data.results.map((r) => (
                <tr key={r.id} className="border-t border-stone-100">
                  <td className="p-3">
                    <div className="flex items-center gap-3">
                      <img src={r.cover_image} alt="" className="h-12 w-16 rounded-lg bg-stone-100 object-cover" />
                      <div><p className="font-medium">{r.title}</p><p className="text-xs text-stone-500">{r.city}</p></div>
                    </div>
                  </td>
                  <td className="p-3">{formatVND(r.price_per_night)}</td>
                  <td className="p-3">{r.avg_rating ? `★ ${r.avg_rating.toFixed(1)} (${r.review_count})` : '—'}</td>
                  <td className="p-3"><Badge status={r.status} map={ROOM_STATUS} /></td>
                  <td className="p-3">
                    <div className="flex justify-end gap-1">
                      {r.status === 'approved' && <Link to={`/rooms/${r.id}`} className="btn-ghost px-2" title="Xem trang công khai"><Eye className="h-4 w-4" /></Link>}
                      {['approved', 'hidden'].includes(r.status) && <button className="btn-ghost px-2" title={r.status === 'hidden' ? 'Hiện phòng' : 'Ẩn phòng'} onClick={() => toggle(r)}>{r.status === 'hidden' ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}</button>}
                      <Link to={`/host/rooms/${r.id}/edit`} className="btn-ghost px-2" title="Sửa"><Pencil className="h-4 w-4" /></Link>
                      <button className="btn-ghost px-2 text-red-600" title="Xóa" onClick={() => remove(r)}><Trash2 className="h-4 w-4" /></button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
