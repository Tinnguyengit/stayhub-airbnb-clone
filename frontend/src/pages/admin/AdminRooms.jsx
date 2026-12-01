import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import toast from 'react-hot-toast'
import { Building2, Check, X } from 'lucide-react'
import { adminApi } from '../../api/services'
import { errorMessage } from '../../api/client'
import { Badge, EmptyState, Modal, PageLoader, Pagination } from '../../components/ui'
import { ROOM_STATUS, formatVND } from '../../utils/format'

const TABS = [['pending', 'Chờ duyệt'], ['approved', 'Đã duyệt'], ['rejected', 'Từ chối'], ['hidden', 'Đã ẩn'], ['', 'Tất cả']]

export default function AdminRooms() {
  const [status, setStatus] = useState('pending')
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null)
  const [preview, setPreview] = useState(null)
  const [reason, setReason] = useState('')
  const load = useCallback(() => adminApi.rooms({ status, page }).then(setData), [status, page])
  useEffect(() => { load() }, [load])

  const open = async (id) => { setReason(''); setPreview(await adminApi.room(id)) }
  const act = async (fn, msg) => { try { await fn(); toast.success(msg); setPreview(null); load() } catch (e) { toast.error(errorMessage(e)) } }

  return (
    <div>
      <h1 className="text-2xl font-bold">Kiểm duyệt phòng</h1>
      <div className="mt-4 flex gap-2 overflow-x-auto border-b border-stone-200">
        {TABS.map(([v, l]) => <button key={v} onClick={() => { setStatus(v); setPage(1) }} className={`shrink-0 border-b-2 px-3 py-2 text-sm font-medium ${status === v ? 'border-stone-900' : 'border-transparent text-stone-500'}`}>{l}</button>)}
      </div>
      {!data ? <PageLoader /> : !data.results.length ? <div className="mt-6"><EmptyState icon={Building2} title="Không có phòng nào" /></div> : (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {data.results.map((r) => (
            <div key={r.id} className="card overflow-hidden">
              <img src={r.cover_image} alt="" className="aspect-[16/9] w-full bg-stone-100 object-cover" />
              <div className="p-4">
                <div className="flex items-start justify-between gap-2"><p className="font-semibold">{r.title}</p><Badge status={r.status} map={ROOM_STATUS} /></div>
                <p className="text-sm text-stone-500">{r.city} · {formatVND(r.price_per_night)}/đêm</p>
                <div className="mt-3 flex gap-2">
                  <button className="btn-outline flex-1" onClick={() => open(r.id)}>Xem chi tiết</button>
                  {r.status === 'pending' && <button className="btn-primary" onClick={() => act(() => adminApi.approve(r.id), 'Đã duyệt phòng.')}><Check className="h-4 w-4" /></button>}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
      {data && <Pagination page={page} count={data.count} onChange={setPage} />}
      <Modal wide open={!!preview} onClose={() => setPreview(null)} title={preview?.title}
        footer={preview && <>
          {preview.status === 'approved' && <Link className="btn-ghost" to={`/rooms/${preview.id}`}>Trang công khai</Link>}
          {preview.status !== 'rejected' && <button className="btn-danger" onClick={() => act(() => adminApi.reject(preview.id, reason), 'Đã từ chối phòng.')}><X className="h-4 w-4" />Từ chối</button>}
          {preview.status !== 'approved' && <button className="btn-primary" onClick={() => act(() => adminApi.approve(preview.id), 'Đã duyệt phòng.')}><Check className="h-4 w-4" />Duyệt</button>}
        </>}>
        {preview && <div className="space-y-3 text-sm">
          <div className="grid grid-cols-3 gap-2">{preview.images.map((i) => <img key={i.id} src={i.image} alt="" className="aspect-[4/3] rounded-lg object-cover" />)}</div>
          <p><b>Chủ nhà:</b> {preview.host.full_name}</p>
          <p><b>Địa chỉ:</b> {preview.address}, {preview.city}</p>
          <p><b>Giá:</b> {formatVND(preview.price_per_night)} / đêm · tối đa {preview.max_guests} khách</p>
          <p><b>Tiện ích:</b> {preview.amenities.map((a) => a.name).join(', ') || '—'}</p>
          <p className="whitespace-pre-line text-stone-700">{preview.description}</p>
          {preview.status !== 'rejected' && <input className="input" placeholder="Lý do từ chối (nếu từ chối)" value={reason} onChange={(e) => setReason(e.target.value)} />}
        </div>}
      </Modal>
    </div>
  )
}

