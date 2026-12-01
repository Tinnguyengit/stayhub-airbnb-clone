import { useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { CircleCheck, CircleX } from 'lucide-react'
import { paymentApi } from '../api/services'
import { PageLoader } from '../components/ui'
import { formatVND } from '../utils/format'

/** Trang VNPay redirect về sau khi thanh toán – gửi query lên backend để xác minh chữ ký. */
export default function PaymentReturn() {
  const { search } = useLocation()
  const [result, setResult] = useState(null)
  const done = useRef(false)

  useEffect(() => {
    if (done.current) return
    done.current = true
    paymentApi.verifyReturn(search).then(setResult)
      .catch(() => setResult({ success: false, message: 'Không xác minh được giao dịch.' }))
  }, [search])

  if (!result) return <PageLoader />
  const Icon = result.success ? CircleCheck : CircleX
  return (
    <div className="flex min-h-[60vh] items-center justify-center px-4">
      <div className="card w-full max-w-md p-8 text-center">
        <Icon className={`mx-auto h-16 w-16 ${result.success ? 'text-emerald-500' : 'text-red-500'}`} />
        <h1 className="mt-4 text-2xl font-bold">{result.success ? 'Thanh toán thành công' : 'Thanh toán thất bại'}</h1>
        <p className="mt-1 text-stone-600">{result.message}</p>
        {result.amount != null && (
          <dl className="mt-6 space-y-2 rounded-xl bg-stone-50 p-4 text-left text-sm">
            <div className="flex justify-between"><dt>Mã đơn</dt><dd className="font-semibold">#{result.booking_id}</dd></div>
            <div className="flex justify-between"><dt>Số tiền</dt><dd className="font-semibold">{formatVND(result.amount)}</dd></div>
            {result.transaction_no && <div className="flex justify-between"><dt>Mã GD VNPay</dt><dd>{result.transaction_no}</dd></div>}
            {result.bank_code && <div className="flex justify-between"><dt>Ngân hàng</dt><dd>{result.bank_code}</dd></div>}
          </dl>
        )}
        <Link to="/my-bookings" className="btn-primary mt-6 w-full">Xem chuyến đi của tôi</Link>
      </div>
    </div>
  )
}
