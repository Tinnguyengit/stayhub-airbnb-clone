import { useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { CircleCheck, CircleX } from 'lucide-react'
import { paymentApi } from '../api/services'
import { PageLoader } from '../components/ui'
import { formatVND } from '../utils/format'
import { tr } from '../i18n'

/** Trang VNPay redirect về sau khi thanh toán – gửi query lên backend để xác minh chữ ký. */
export default function PaymentReturn() {
  const { search } = useLocation()
  const [result, setResult] = useState(null)
  const done = useRef(false)

  useEffect(() => {
    if (done.current) return
    done.current = true
    paymentApi.verifyReturn(search).then(setResult)
      .catch(() => setResult({ success: false, message: tr('Không xác minh được giao dịch.', 'Could not verify the transaction.') }))
  }, [search])

  if (!result) return <PageLoader />
  const Icon = result.success ? CircleCheck : CircleX
  return (
    <div className="flex min-h-[60vh] items-center justify-center px-4">
      <div className="card w-full max-w-md p-8 text-center">
        <Icon className={`mx-auto h-16 w-16 ${result.success ? 'text-emerald-500' : 'text-red-500'}`} />
        <h1 className="mt-4 text-2xl font-bold">{result.success ? tr('Thanh toán thành công', 'Payment successful') : tr('Thanh toán thất bại', 'Payment failed')}</h1>
        <p className="mt-1 text-stone-600">{result.message}</p>
        {result.amount != null && (
          <dl className="mt-6 space-y-2 rounded-xl bg-stone-50 p-4 text-left text-sm">
            <div className="flex justify-between"><dt>{tr('Mã đơn', 'Booking ID')}</dt><dd className="font-semibold">#{result.booking_id}</dd></div>
            <div className="flex justify-between"><dt>{tr('Số tiền', 'Amount')}</dt><dd className="font-semibold">{formatVND(result.amount)}</dd></div>
            {result.transaction_no && <div className="flex justify-between"><dt>{tr('Mã GD VNPay', 'VNPay transaction ID')}</dt><dd>{result.transaction_no}</dd></div>}
            {result.bank_code && <div className="flex justify-between"><dt>{tr('Ngân hàng', 'Bank')}</dt><dd>{result.bank_code}</dd></div>}
          </dl>
        )}
        <Link to="/my-bookings" className="btn-primary mt-6 w-full">{tr('Xem chuyến đi của tôi', 'View my trips')}</Link>
      </div>
    </div>
  )
}
