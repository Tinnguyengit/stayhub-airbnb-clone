import { MessageSquare, Star } from 'lucide-react'
import { formatDate } from '../utils/format'
import { EmptyState, Pagination } from './ui'
import { tr } from '../i18n'

export default function ReviewList({ data, onPage, page = 1, renderAction }) {
  if (!data) return null
  if (!data.results.length) return <EmptyState icon={MessageSquare} title={tr('Chưa có đánh giá nào', 'No reviews yet')} />
  return (
    <>
      <div className="grid gap-6 md:grid-cols-2">
        {data.results.map((r) => (
          <div key={r.id}>
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-stone-200 font-semibold">{r.guest.full_name.split(' ').pop()[0]}</span>
              <div>
                <p className="font-semibold">{r.guest.full_name}</p>
                <p className="text-xs text-stone-500">{formatDate(r.created_at, "'tháng' MM, yyyy")}{r.room_title && ` · ${r.room_title}`}</p>
              </div>
            </div>
            <div className="mt-2 flex gap-0.5">{Array.from({ length: 5 }, (_, i) => <Star key={i} className={`h-3.5 w-3.5 ${i < r.rating ? 'fill-gray-900 text-stone-900' : 'text-stone-300'}`} />)}</div>
            <p className="mt-1 text-stone-700">{r.comment}</p>
            {r.host_reply && (
              <div className="mt-2 rounded-lg bg-stone-50 p-3 text-sm">
                <p className="font-semibold">{tr('Phản hồi từ chủ nhà', 'Host response')}</p>
                <p className="text-stone-700">{r.host_reply}</p>
              </div>
            )}
            {renderAction?.(r)}
          </div>
        ))}
      </div>
      <Pagination page={page} count={data.count} onChange={onPage} />
    </>
  )
}
