import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import toast from 'react-hot-toast'
import { BedDouble, CalendarDays, CreditCard, DoorOpen, Luggage, QrCode, Star, Users, Wallet, X } from 'lucide-react'
import { bookingApi, paymentApi, reviewApi } from '../api/services'
import { errorMessage } from '../api/client'
import { Badge, EmptyState, Modal, PageLoader, StarInput } from '../components/ui'
import { BOOKING_STATUS, formatDate, formatVND, guestsText } from '../utils/format'

const TABS = [['', 'Tất cả'], ['confirmed', 'Đã giữ chỗ'], ['paid', 'Đã thanh toán'], ['completed', 'Đã ở'], ['cancelled', 'Đã hủy']]
const BANKS = [['', 'Chọn tại VNPay'], ['NCB', 'Ngân hàng NCB (thẻ test)'], ['VNPAYQR', 'VNPay QR'], ['INTCARD', 'Thẻ quốc tế']]

export default function MyBookings() {
  const [params] = useSearchParams()
  const highlight = Number(params.get('highlight'))
  const [status, setStatus] = useState('')
  const [data, setData] = useState(null)
  const [cancelling, setCancelling] = useState(null)
  const [paying, setPaying] = useState(null)
  const [bank, setBank] = useState('NCB')
  const [reviewing, setReviewing] = useState(null)
  const [review, setReview] = useState({ rating: 5, comment: '' })

  const load = useCallback(() => bookingApi.mine({ status, page_size: 50 }).then(setData), [status])
  useEffect(() => { load() }, [load])

  const pay = async () => {
    try {
      const { payment_url } = await paymentApi.create(paying.id, bank)
      window.location.href = payment_url   // chuyển sang cổng VNPay
    } catch (e) { toast.error(errorMessage(e)) }
  }
  const cancel = async (reason) => {
    try {
      const r = await bookingApi.cancel(cancelling.id, reason)
      toast.success(r.refund_amount != null ? `Đã hủy. Hoàn tiền ${formatVND(r.refund_amount)}` : 'Đã hủy đặt phòng.')
      setCancelling(null); load()
    } catch (e) { toast.error(errorMessage(e)) }
  }
  const submitReview = async () => {
    try {
      await reviewApi.create({ booking_id: reviewing.id, ...review })
      toast.success('Cảm ơn bạn đã đánh giá!')
      setReviewing(null); setReview({ rating: 5, comment: '' }); load()
    } catch (e) { toast.error(errorMessage(e)) }
  }

  return (
    <div className="container-page py-8">
      <h1 className="text-2xl font-bold">Chuyến đi của tôi</h1>
      <div className="mt-4 flex gap-2 overflow-x-auto border-b border-stone-200">
        {TABS.map(([v, l]) => (
          <button key={v} onClick={() => setStatus(v)} className={`shrink-0 border-b-2 px-3 py-2 text-sm font-medium ${status === v ? 'border-stone-900 text-stone-900' : 'border-transparent text-stone-500'}`}>{l}</button>
        ))}
      </div>
      {!data ? <PageLoader /> : !data.results.length
        ? <div className="mt-6"><EmptyState icon={Luggage} title="Chưa có chuyến đi nào"><Link to="/" className="text-brand-600">Khám phá chỗ ở ngay</Link></EmptyState></div>
        : (
          <div className="mt-6 space-y-4">
            {data.results.map((b) => (
              <div key={b.id} className={`card flex flex-col gap-4 p-4 sm:flex-row ${b.id === highlight ? 'ring-2 ring-brand-500' : ''}`}>
                <Link to={`/rooms/${b.room.id}`} className="h-32 w-full shrink-0 overflow-hidden rounded-xl bg-stone-100 sm:w-48">
                  {b.room.cover_image && <img src={b.room.cover_image} alt="" className="h-full w-full object-cover" />}
                </Link>
                <div className="flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <Link to={`/rooms/${b.room.id}`} className="font-semibold hover:underline">{b.room.title}</Link>
                    <Badge status={b.status} map={BOOKING_STATUS} />
                  </div>
                  <p className="text-sm text-stone-500">{b.room.city} · Mã đơn #{b.id}</p>
                  <p className="mt-2 flex items-center gap-2 text-sm"><CalendarDays className="h-4 w-4" />{formatDate(b.check_in)} → {formatDate(b.check_out)} · {b.nights} đêm</p>
                  <p className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-stone-600">
                    {b.category && <span className="flex items-center gap-1"><BedDouble className="h-4 w-4" />{b.category.name}</span>}
                    <span className="flex items-center gap-1"><Users className="h-4 w-4" />{guestsText(b)}</span>
                    <span className="flex items-center gap-1"><Wallet className="h-4 w-4" />{b.payment_method_display}</span>
                    {b.unit
                      ? <span className="flex items-center gap-1 font-medium text-emerald-700"><DoorOpen className="h-4 w-4" />Phòng {b.unit.code}</span>
                      : ['confirmed', 'paid'].includes(b.status) && <span className="flex items-center gap-1 text-stone-500"><DoorOpen className="h-4 w-4" />Chủ nhà đang xếp phòng</span>}
                  </p>
                  <p className="mt-1 text-sm">Tổng tiền: <b>{formatVND(b.total_price)}</b>
                    {b.payment?.status === 'refunded' && <span className="ml-2 text-emerald-700">(đã hoàn {formatVND(b.payment.refund_amount)})</span>}</p>
                  {b.cancel_reason && <p className="mt-1 text-sm text-red-600">Lý do: {b.cancel_reason}</p>}
                  {b.hold_expires_at && <p className="mt-1 text-xs text-amber-700">Giữ chỗ đến {formatDate(b.hold_expires_at, 'HH:mm dd/MM')} – vui lòng thanh toán trước thời điểm này.</p>}
                </div>
                <div className="flex shrink-0 flex-row gap-2 sm:flex-col sm:justify-center">
                  {b.status === 'confirmed' && b.payment_method === 'vnpay' && <button className="btn-primary" onClick={() => setPaying(b)}><CreditCard className="h-4 w-4" />Thanh toán VNPay</button>}
                  {b.status === 'confirmed' && b.payment_method === 'bank' && <Link className="btn-primary" to={`/pay/bank/${b.id}`}><QrCode className="h-4 w-4" />Chuyển khoản</Link>}
                  {b.status === 'confirmed' && b.payment_method === 'cash' && <span className="rounded-lg bg-emerald-50 px-3 py-2 text-center text-xs font-medium text-emerald-800">Đặt phòng thành công<br />Thanh toán khi đến nơi</span>}
                  {['pending', 'confirmed', 'paid'].includes(b.status) && <button className="btn-outline" onClick={() => setCancelling(b)}><X className="h-4 w-4" />Hủy</button>}
                  {b.can_review && <button className="btn-primary" onClick={() => setReviewing(b)}><Star className="h-4 w-4" />Đánh giá</button>}
                  {b.review_id && <span className="text-sm text-stone-500">Đã đánh giá</span>}
                </div>
              </div>
            ))}
          </div>
        )}

      <Modal open={!!paying} onClose={() => setPaying(null)} title="Thanh toán qua VNPay"
        footer={<><button className="btn-ghost" onClick={() => setPaying(null)}>Đóng</button><button className="btn-primary" onClick={pay}>Tiếp tục thanh toán</button></>}>
        {paying && <div className="space-y-3 text-sm">
          <p>Đơn #{paying.id} – {paying.room.title}</p>
          <p className="text-lg">Số tiền: <b>{formatVND(paying.total_price)}</b></p>
          <div><label className="label">Phương thức</label>
            <select className="input" value={bank} onChange={(e) => setBank(e.target.value)}>{BANKS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></div>
          <p className="rounded-lg bg-blue-50 p-3 text-xs text-blue-800">Thẻ test sandbox: NCB · 9704198526191432198 · NGUYEN VAN A · 07/15 · OTP 123456</p>
        </div>}
      </Modal>

      <CancelModal booking={cancelling} onClose={() => setCancelling(null)} onConfirm={cancel} />

      <Modal open={!!reviewing} onClose={() => setReviewing(null)} title={`Đánh giá: ${reviewing?.room.title || ''}`}
        footer={<><button className="btn-ghost" onClick={() => setReviewing(null)}>Để sau</button><button className="btn-primary" disabled={!review.comment.trim()} onClick={submitReview}>Gửi đánh giá</button></>}>
        <div className="space-y-4">
          <StarInput value={review.rating} onChange={(rating) => setReview({ ...review, rating })} />
          <textarea className="input" rows={4} placeholder="Chia sẻ trải nghiệm của bạn..." value={review.comment} onChange={(e) => setReview({ ...review, comment: e.target.value })} />
        </div>
      </Modal>
    </div>
  )
}

function CancelModal({ booking, onClose, onConfirm }) {
  const [reason, setReason] = useState('')
  if (!booking) return null
  const days = Math.ceil((new Date(booking.check_in) - new Date()) / 86400000)
  const percent = days >= 3 ? 100 : days >= 1 ? 50 : 0
  return (
    <Modal open onClose={onClose} title="Hủy đặt phòng"
      footer={<><button className="btn-ghost" onClick={onClose}>Không hủy</button><button className="btn-danger" onClick={() => onConfirm(reason)}>Xác nhận hủy</button></>}>
      <div className="space-y-3 text-sm">
        {booking.status === 'paid'
          ? <p className="rounded-lg bg-amber-50 p-3 text-amber-800">Chính sách: hủy trước ≥ 3 ngày hoàn 100%, trước 1–2 ngày hoàn 50%. Dự kiến hoàn <b>{percent}%</b> = {formatVND(booking.total_price * percent / 100)}.</p>
          : <p>Đơn chưa thanh toán nên bạn sẽ không mất phí.</p>}
        <textarea className="input" rows={3} placeholder="Lý do hủy (không bắt buộc)" value={reason} onChange={(e) => setReason(e.target.value)} />
      </div>
    </Modal>
  )
}
