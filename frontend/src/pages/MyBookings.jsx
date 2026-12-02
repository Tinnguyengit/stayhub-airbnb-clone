import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import toast from 'react-hot-toast'
import { BedDouble, CalendarDays, CreditCard, DoorOpen, Luggage, QrCode, Star, Users, Wallet, X } from 'lucide-react'
import { bookingApi, paymentApi, reviewApi } from '../api/services'
import { errorMessage } from '../api/client'
import { Badge, EmptyState, Modal, PageLoader, StarInput } from '../components/ui'
import { BOOKING_STATUS, formatDate, formatVND, guestsText } from '../utils/format'
import { tr } from '../i18n'

const TABS = () => [['', tr('Tất cả', 'All')], ['confirmed', tr('Đã giữ chỗ', 'Held')], ['paid', tr('Đã thanh toán', 'Paid')], ['completed', tr('Đã ở', 'Stayed')], ['cancelled', tr('Đã hủy', 'Cancelled')]]
const BANKS = () => [['', tr('Chọn tại VNPay', 'Choose at VNPay')], ['NCB', tr('Ngân hàng NCB (thẻ test)', 'NCB bank (test card)')], ['VNPAYQR', 'VNPay QR'], ['INTCARD', tr('Thẻ quốc tế', 'International card')]]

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
      toast.success(r.refund_amount != null ? tr(`Đã hủy. Hoàn tiền ${formatVND(r.refund_amount)}`, `Cancelled. Refund ${formatVND(r.refund_amount)}`) : tr('Đã hủy đặt phòng.', 'Booking cancelled.'))
      setCancelling(null); load()
    } catch (e) { toast.error(errorMessage(e)) }
  }
  const submitReview = async () => {
    try {
      await reviewApi.create({ booking_id: reviewing.id, ...review })
      toast.success(tr('Cảm ơn bạn đã đánh giá!', 'Thanks for your review!'))
      setReviewing(null); setReview({ rating: 5, comment: '' }); load()
    } catch (e) { toast.error(errorMessage(e)) }
  }

  return (
    <div className="container-page py-8">
      <h1 className="text-2xl font-bold">{tr('Chuyến đi của tôi', 'My trips')}</h1>
      <div className="mt-4 flex gap-2 overflow-x-auto border-b border-stone-200">
        {TABS().map(([v, l]) => (
          <button key={v} onClick={() => setStatus(v)} className={`shrink-0 border-b-2 px-3 py-2 text-sm font-medium ${status === v ? 'border-stone-900 text-stone-900' : 'border-transparent text-stone-500'}`}>{l}</button>
        ))}
      </div>
      {!data ? <PageLoader /> : !data.results.length
        ? <div className="mt-6"><EmptyState icon={Luggage} title={tr('Chưa có chuyến đi nào', 'No trips yet')}><Link to="/" className="text-brand-600">{tr('Khám phá chỗ ở ngay', 'Explore stays now')}</Link></EmptyState></div>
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
                  <p className="text-sm text-stone-500">{b.room.city} {tr('· Mã đơn #', '· Booking #')}{b.id}</p>
                  <p className="mt-2 flex items-center gap-2 text-sm"><CalendarDays className="h-4 w-4" />{formatDate(b.check_in)} → {formatDate(b.check_out)} · {b.nights} {tr('đêm', 'nights')}</p>
                  <p className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-stone-600">
                    {b.category && <span className="flex items-center gap-1"><BedDouble className="h-4 w-4" />{b.rooms_count > 1 && <b>{b.rooms_count} ×</b>}{b.category.name}</span>}
                    <span className="flex items-center gap-1"><Users className="h-4 w-4" />{guestsText(b)}</span>
                    <span className="flex items-center gap-1"><Wallet className="h-4 w-4" />{b.payment_method_display}</span>
                    {b.unit
                      ? <span className="flex items-center gap-1 font-medium text-emerald-700"><DoorOpen className="h-4 w-4" />{b.rooms_count > 1 ? tr('Các phòng', 'Rooms') : tr('Phòng', 'Room')} {(b.units?.length ? b.units : [b.unit]).map((u) => u.code + (u.returned && b.status === 'paid' ? tr(' (đã trả)', ' (checked out)') : '')).join(', ')}</span>
                      : ['confirmed', 'paid'].includes(b.status) && <span className="flex items-center gap-1 text-stone-500"><DoorOpen className="h-4 w-4" />{tr('Chủ nhà đang xếp phòng', 'Host is assigning your room')}</span>}
                  </p>
                  <p className="mt-1 text-sm">{tr('Tổng tiền:', 'Total:')} <b>{formatVND(b.total_price)}</b>
                    {b.payment?.status === 'refunded' && <span className="ml-2 text-emerald-700">{tr('(đã hoàn', '(refunded')} {formatVND(b.payment.refund_amount)})</span>}</p>
                  {b.cancel_reason && <p className="mt-1 text-sm text-red-600">{tr('Lý do:', 'Reason:')} {b.cancel_reason}</p>}
                  {b.hold_expires_at && <p className="mt-1 text-xs text-amber-700">{tr('Giữ chỗ đến', 'Held until')} {formatDate(b.hold_expires_at, 'HH:mm dd/MM')} {tr('– vui lòng thanh toán trước thời điểm này.', '– please pay before then.')}</p>}
                </div>
                <div className="flex shrink-0 flex-row gap-2 sm:flex-col sm:justify-center">
                  {b.status === 'confirmed' && b.payment_method === 'vnpay' && <button className="btn-primary" onClick={() => setPaying(b)}><CreditCard className="h-4 w-4" />{tr('Thanh toán VNPay', 'Pay with VNPay')}</button>}
                  {b.status === 'confirmed' && b.payment_method === 'bank' && <Link className="btn-primary" to={`/pay/bank/${b.id}`}><QrCode className="h-4 w-4" />{tr('Chuyển khoản', 'Bank transfer')}</Link>}
                  {b.status === 'confirmed' && b.payment_method === 'cash' && <span className="rounded-lg bg-emerald-50 px-3 py-2 text-center text-xs font-medium text-emerald-800">{tr('Đặt phòng thành công', 'Booked')}<br />{tr('Thanh toán khi đến nơi', 'Pay at property')}</span>}
                  {['pending', 'confirmed', 'paid'].includes(b.status) && <button className="btn-outline" onClick={() => setCancelling(b)}><X className="h-4 w-4" />{tr('Hủy', 'Cancel')}</button>}
                  {b.can_review && <button className="btn-primary" onClick={() => setReviewing(b)}><Star className="h-4 w-4" />{tr('Đánh giá', 'Reviews')}</button>}
                  {b.review_id && <span className="text-sm text-stone-500">{tr('Đã đánh giá', 'Reviewed')}</span>}
                </div>
              </div>
            ))}
          </div>
        )}

      <Modal open={!!paying} onClose={() => setPaying(null)} title={tr('Thanh toán qua VNPay', 'Pay via VNPay')}
        footer={<><button className="btn-ghost" onClick={() => setPaying(null)}>{tr('Đóng', 'Close')}</button><button className="btn-primary" onClick={pay}>{tr('Tiếp tục thanh toán', 'Continue to payment')}</button></>}>
        {paying && <div className="space-y-3 text-sm">
          <p>{tr('Đơn #', 'Booking #')}{paying.id} – {paying.room.title}</p>
          <p className="text-lg">{tr('Số tiền:', 'Amount:')} <b>{formatVND(paying.total_price)}</b></p>
          <div><label className="label">{tr('Phương thức', 'Method')}</label>
            <select className="input" value={bank} onChange={(e) => setBank(e.target.value)}>{BANKS().map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></div>
          <p className="rounded-lg bg-blue-50 p-3 text-xs text-blue-800">{tr('Thẻ test sandbox: NCB · 9704198526191432198 · NGUYEN VAN A · 07/15 · OTP 123456', 'Sandbox test card: NCB · 9704198526191432198 · NGUYEN VAN A · 07/15 · OTP 123456')}</p>
        </div>}
      </Modal>

      <CancelModal booking={cancelling} onClose={() => setCancelling(null)} onConfirm={cancel} />

      <Modal open={!!reviewing} onClose={() => setReviewing(null)} title={tr(`Đánh giá: ${reviewing?.room.title || ''}`, `Review: ${reviewing?.room.title || ''}`)}
        footer={<><button className="btn-ghost" onClick={() => setReviewing(null)}>{tr('Để sau', 'Later')}</button><button className="btn-primary" disabled={!review.comment.trim()} onClick={submitReview}>{tr('Gửi đánh giá', 'Submit review')}</button></>}>
        <div className="space-y-4">
          <StarInput value={review.rating} onChange={(rating) => setReview({ ...review, rating })} />
          <textarea className="input" rows={4} placeholder={tr('Chia sẻ trải nghiệm của bạn...', 'Share your experience...')} value={review.comment} onChange={(e) => setReview({ ...review, comment: e.target.value })} />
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
    <Modal open onClose={onClose} title={tr('Hủy đặt phòng', 'Cancel booking')}
      footer={<><button className="btn-ghost" onClick={onClose}>{tr('Không hủy', 'Keep booking')}</button><button className="btn-danger" onClick={() => onConfirm(reason)}>{tr('Xác nhận hủy', 'Confirm cancellation')}</button></>}>
      <div className="space-y-3 text-sm">
        {booking.status === 'paid'
          ? <p className="rounded-lg bg-amber-50 p-3 text-amber-800">{tr('Chính sách: hủy trước ≥ 3 ngày hoàn 100%, trước 1–2 ngày hoàn 50%. Dự kiến hoàn', 'Policy: cancel ≥ 3 days before for 100% refund, 1–2 days for 50%. Estimated refund')} <b>{percent}%</b> = {formatVND(booking.total_price * percent / 100)}.</p>
          : <p>{tr('Đơn chưa thanh toán nên bạn sẽ không mất phí.', 'This booking is unpaid, so there is no fee.')}</p>}
        <textarea className="input" rows={3} placeholder={tr('Lý do hủy (không bắt buộc)', 'Reason (optional)')} value={reason} onChange={(e) => setReason(e.target.value)} />
      </div>
    </Modal>
  )
}
