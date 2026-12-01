import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { Eye, EyeOff, Star, Trash2 } from 'lucide-react'
import { adminApi } from '../../api/services'
import { PageLoader, Pagination } from '../../components/ui'
import { formatDate } from '../../utils/format'

export default function AdminReviews() {
  const [page, setPage] = useState(1)
  const [rating, setRating] = useState('')
  const [data, setData] = useState(null)
  const load = useCallback(() => adminApi.reviews({ page, rating }).then(setData), [page, rating])
  useEffect(() => { load() }, [load])

  return (
    <div>
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Quản lý đánh giá</h1>
        <select className="input w-auto" value={rating} onChange={(e) => { setRating(e.target.value); setPage(1) }}>
          <option value="">Tất cả số sao</option>{[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>{n} sao</option>)}
        </select>
      </div>
      {!data ? <PageLoader /> : (
        <div className="mt-4 space-y-3">
          {data.results.map((r) => (
            <div key={r.id} className={`card flex items-start justify-between gap-4 p-4 ${r.is_visible ? '' : 'opacity-60'}`}>
              <div>
                <p className="text-sm"><b>{r.guest.full_name}</b> → {r.room_title} · <span className="text-stone-500">{formatDate(r.created_at)}</span></p>
                <p className="mt-1 flex gap-0.5">{Array.from({ length: 5 }, (_, i) => <Star key={i} className={`h-3.5 w-3.5 ${i < r.rating ? 'fill-amber-400 text-amber-400' : 'text-stone-300'}`} />)}</p>
                <p className="mt-1 text-sm text-stone-700">{r.comment}</p>
              </div>
              <div className="flex shrink-0 gap-1">
                <button className="btn-ghost px-2" title={r.is_visible ? 'Ẩn' : 'Hiện'} onClick={async () => { await adminApi.toggleReview(r.id); load() }}>{r.is_visible ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}</button>
                <button className="btn-ghost px-2 text-red-600" title="Xóa" onClick={async () => { if (window.confirm('Xóa đánh giá này?')) { await adminApi.deleteReview(r.id); toast.success('Đã xóa.'); load() } }}><Trash2 className="h-4 w-4" /></button>
              </div>
            </div>
          ))}
        </div>
      )}
      {data && <Pagination page={page} count={data.count} pageSize={12} onChange={setPage} />}
    </div>
  )
}
