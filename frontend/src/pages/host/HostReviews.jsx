import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { reviewApi } from '../../api/services'
import { errorMessage } from '../../api/client'
import ReviewList from '../../components/ReviewList'
import { PageLoader } from '../../components/ui'

export default function HostReviews() {
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null)
  const [drafts, setDrafts] = useState({})
  const load = useCallback(() => reviewApi.forHost({ page }).then(setData), [page])
  useEffect(() => { load() }, [load])

  const reply = async (id) => {
    try { await reviewApi.reply(id, drafts[id]); toast.success('Đã gửi phản hồi.'); setDrafts({ ...drafts, [id]: '' }); load() } catch (e) { toast.error(errorMessage(e)) }
  }
  if (!data) return <PageLoader />
  return (
    <div>
      <h1 className="mb-6 text-2xl font-bold">Đánh giá từ khách <span className="text-base font-normal text-stone-500">({data.count})</span></h1>
      <div className="card p-6">
        <ReviewList data={data} page={page} onPage={setPage} renderAction={(r) => !r.host_reply && (
          <div className="mt-2 flex gap-2">
            <input className="input" placeholder="Viết phản hồi..." value={drafts[r.id] || ''} onChange={(e) => setDrafts({ ...drafts, [r.id]: e.target.value })} />
            <button className="btn-primary" disabled={!drafts[r.id]?.trim()} onClick={() => reply(r.id)}>Gửi</button>
          </div>
        )} />
      </div>
    </div>
  )
}
