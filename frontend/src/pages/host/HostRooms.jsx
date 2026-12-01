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
      <div className="mb-6 flex flex-wrap items-start justify-between gap-3">
        <div><h1 className="text-2xl font-bold">Phòng của tôi</h1><p className="text-sm text-stone-500">Bạn đang quản lý {data.count} căn hộ do chính bạn đăng – căn hộ của chủ nhà khác không hiển thị tại đây.</p></div>
        <Link to="/host/rooms/new" className="btn-primary shrink-0"><Plus className="h-4 w-4" />Thêm phòng</Link>
      </div>
      {!data.results.length ? <EmptyState icon={Building2} title="Bạn chưa đăng phòng nào"><Link className="text-brand-600" to="/host/rooms/new">Đăng phòng đầu tiên</Link></EmptyState> : (
        <>
        {/* Điện thoại: dạng thẻ */}
        <div className="space-y-3 md:hidden">
          {data.results.map((r) => (
            <div key={r.id} className="card p-3">
              <div className="flex gap-3">
                <img src={r.cover_image} alt="" className="h-20 w-24 shrink-0 rounded-xl bg-stone-100 object-cover" />
                <div className="min-w-0 flex-1">
                  <p className="line-clamp-2 font-semibold leading-snug">{r.title}</p>
                  <p className="text-xs text-stone-500">{r.city}</p>
                  <p className="mt-1 text-sm"><b>{formatVND(r.price_per_night)}</b><span className="text-stone-500"> / đêm</span></p>
                </div>
              </div>
              <div className="mt-3 flex items-center justify-between gap-2 border-t border-stone-100 pt-3">
                <div className="flex min-w-0 items-center gap-2 text-sm">
                  <Badge status={r.status} map={ROOM_STATUS} />
                  {r.avg_rating ? <span className="whitespace-nowrap text-stone-600">★ {r.avg_rating.toFixed(1)} ({r.review_count})</span> : null}
                </div>
                <Actions r={r} toggle={toggle} remove={remove} />
              </div>
            </div>
          ))}
        </div>
        {/* Máy tính: dạng bảng */}
        <div className="card hidden overflow-x-auto md:block">
          <table className="w-full text-sm">
            <thead className="bg-stone-50/80 text-left text-[11px] font-semibold uppercase tracking-wider text-stone-500">
              <tr><th className="p-3">Phòng</th><th className="p-3">Giá / đêm</th><th className="p-3">Đánh giá</th><th className="p-3">Trạng thái</th><th className="p-3 text-right">Thao tác</th></tr>
            </thead>
            <tbody>
              {data.results.map((r) => (
                <tr key={r.id} className="border-t border-stone-100">
                  <td className="p-3">
                    <div className="flex items-center gap-3">
                      <img src={r.cover_image} alt="" className="h-12 w-16 shrink-0 rounded-lg bg-stone-100 object-cover" />
                      <div className="min-w-0"><p className="line-clamp-2 min-w-40 font-medium">{r.title}</p><p className="text-xs text-stone-500">{r.city}</p></div>
                    </div>
                  </td>
                  <td className="whitespace-nowrap p-3">{formatVND(r.price_per_night)}</td>
                  <td className="whitespace-nowrap p-3">{r.avg_rating ? `★ ${r.avg_rating.toFixed(1)} (${r.review_count})` : '—'}</td>
                  <td className="p-3"><Badge status={r.status} map={ROOM_STATUS} /></td>
                  <td className="p-3"><Actions r={r} toggle={toggle} remove={remove} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        </>
      )}
    </div>
  )
}

function Actions({ r, toggle, remove }) {
  return (
    <div className="flex shrink-0 justify-end gap-1">
      {r.status === 'approved' && <Link to={`/rooms/${r.id}`} className="btn-ghost px-2" title="Xem trang công khai" aria-label="Xem trang công khai"><Eye className="h-4 w-4" /></Link>}
      {['approved', 'hidden'].includes(r.status) && <button className="btn-ghost px-2" title={r.status === 'hidden' ? 'Hiện phòng' : 'Ẩn phòng'} aria-label={r.status === 'hidden' ? 'Hiện phòng' : 'Ẩn phòng'} onClick={() => toggle(r)}>{r.status === 'hidden' ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}</button>}
      <Link to={`/host/rooms/${r.id}/edit`} className="btn-ghost px-2" title="Sửa" aria-label="Sửa"><Pencil className="h-4 w-4" /></Link>
      <button className="btn-ghost px-2 text-red-600" title="Xóa" aria-label="Xóa" onClick={() => remove(r)}><Trash2 className="h-4 w-4" /></button>
    </div>
  )
}
