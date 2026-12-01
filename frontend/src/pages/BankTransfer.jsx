import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import QRCode from 'qrcode'
import toast from 'react-hot-toast'
import { CheckCircle2, Clock, Copy, Download, Landmark, ShieldCheck } from 'lucide-react'
import { paymentApi } from '../api/services'
import { errorMessage } from '../api/client'
import { PageLoader, Spinner } from '../components/ui'
import { formatVND } from '../utils/format'
import { tr } from '../i18n'

/**
 * Trang chuyển khoản bằng mã VietQR: khách lưu mã / quét bằng app ngân hàng (app tự điền số tài khoản,
 * số tiền và nội dung), sau đó bấm “Hoàn thành thanh toán” để hoàn tất đặt phòng.
 */
export default function BankTransfer() {
  const { id } = useParams()
  const [info, setInfo] = useState(null)
  const [error, setError] = useState('')
  const [qr, setQr] = useState('')
  const [done, setDone] = useState(null)
  const [sending, setSending] = useState(false)
  const [left, setLeft] = useState(null)
  const canvasRef = useRef(null)

  useEffect(() => {
    paymentApi.bankQR(id).then(setInfo).catch((e) => setError(errorMessage(e)))
  }, [id])

  useEffect(() => {
    if (!info) return
    QRCode.toDataURL(info.qr_payload, { width: 560, margin: 2, errorCorrectionLevel: 'M', color: { dark: '#111827' } })
      .then(setQr)
  }, [info])

  useEffect(() => {
    if (!info?.hold_expires_at) return
    const tick = () => setLeft(Math.max(0, Math.floor((new Date(info.hold_expires_at) - Date.now()) / 1000)))
    tick()
    const t = setInterval(tick, 1000)
    return () => clearInterval(t)
  }, [info])

  // Ảnh tải về: mã QR + thông tin chuyển khoản, để khách lưu vào máy rồi mở bằng app ngân hàng
  const download = () => {
    const c = canvasRef.current
    const ctx = c.getContext('2d')
    const img = new Image()
    img.onload = () => {
      c.width = 640; c.height = 860
      ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, c.width, c.height)
      ctx.fillStyle = '#e11d48'; ctx.font = 'bold 34px sans-serif'; ctx.textAlign = 'center'
      ctx.fillText('StayHub · VietQR', 320, 58)
      ctx.drawImage(img, 60, 80, 520, 520)
      ctx.fillStyle = '#111827'; ctx.font = 'bold 30px sans-serif'
      ctx.fillText(formatVND(info.amount), 320, 650)
      ctx.font = '22px sans-serif'; ctx.fillStyle = '#44403c'
      ctx.fillText(`${info.bank_name} · ${info.account_no}`, 320, 695)
      ctx.fillText(info.account_name, 320, 730)
      ctx.fillText(tr(`Nội dung: ${info.content}`, `Note: ${info.content}`), 320, 770)
      const a = document.createElement('a')
      a.download = `VietQR-StayHub-DP${info.booking_id}.png`
      a.href = c.toDataURL('image/png')
      a.click()
    }
    img.src = qr
  }

  const copy = (text, label) => { navigator.clipboard?.writeText(String(text)); toast.success(tr(`Đã sao chép ${label}`, `Copied ${label}`)) }

  const complete = async () => {
    setSending(true)
    try { setDone(await paymentApi.bankComplete(Number(id))) } catch (e) { toast.error(errorMessage(e)) } finally { setSending(false) }
  }

  if (done) return (
    <div className="container-page flex justify-center py-16">
      <div className="card max-w-md animate-fade-up p-8 text-center">
        <CheckCircle2 className="mx-auto h-16 w-16 text-emerald-500" />
        <h1 className="mt-4 text-2xl font-bold">{tr('Đặt phòng hoàn tất!', 'Booking complete!')}</h1>
        <p className="mt-2 text-stone-600">{done.message}</p>
        <p className="mt-4 text-lg">{tr('Đơn #', 'Booking #')}{done.booking_id} · <b>{formatVND(done.amount)}</b></p>
        <div className="mt-6 flex justify-center gap-3">
          <Link to={`/my-bookings?highlight=${done.booking_id}`} className="btn-primary">{tr('Xem chuyến đi', 'View trip')}</Link>
          <Link to="/" className="btn-outline">{tr('Về trang chủ', 'Back to home')}</Link>
        </div>
      </div>
    </div>
  )
  if (error) return (
    <div className="container-page py-16 text-center">
      <p className="text-lg font-semibold">{tr('Không thể thanh toán đơn này', 'This booking can\'t be paid')}</p>
      <p className="mt-2 text-stone-500">{error}</p>
      <Link to="/my-bookings" className="btn-outline mt-6 inline-flex">{tr('Về chuyến đi của tôi', 'Back to my trips')}</Link>
    </div>
  )
  if (!info) return <PageLoader />

  const mm = left != null ? `${String(Math.floor(left / 60)).padStart(2, '0')}:${String(left % 60).padStart(2, '0')}` : null
  return (
    <div className="container-page py-8">
      <h1 className="text-2xl font-bold">{tr('Chuyển khoản bằng mã VietQR', 'Pay by VietQR bank transfer')}</h1>
      <p className="mt-1 text-stone-500">{tr('Đơn đặt phòng #', 'Booking #')}{info.booking_id}{mm && <span className="ml-2 inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-sm font-medium text-amber-800"><Clock className="h-3.5 w-3.5" />{tr('Giữ chỗ còn', 'Held for')} {mm}</span>}</p>

      <div className="mt-6 grid gap-6 lg:grid-cols-[400px_1fr]">
        <div className="card p-6 text-center">
          {qr ? <img src={qr} alt={tr('Mã VietQR', 'VietQR code')} className="mx-auto w-full max-w-[320px] rounded-2xl" /> : <Spinner className="mx-auto my-24 h-8 w-8" />}
          <p className="mt-3 text-sm text-stone-500">{tr('Mở app ngân hàng → Quét mã QR (hoặc chọn ảnh đã lưu)', 'Open your banking app → Scan QR (or pick the saved image)')}</p>
          <button className="btn-outline mt-4 w-full" onClick={download} disabled={!qr}><Download className="h-4 w-4" />{tr('Lưu mã QR về máy', 'Save QR image')}</button>
          <canvas ref={canvasRef} className="hidden" />
        </div>

        <div className="space-y-5">
          <div className="card divide-y divide-stone-100 p-2">
            {[
              [tr('Ngân hàng', 'Bank'), info.bank_name, null],
              [tr('Số tài khoản', 'Account number'), info.account_no, tr('số tài khoản', 'account number')],
              [tr('Chủ tài khoản', 'Account holder'), info.account_name, null],
              [tr('Số tiền', 'Amount'), formatVND(info.amount), tr('số tiền', 'amount'), info.amount],
              [tr('Nội dung', 'Transfer note'), info.content, tr('nội dung', 'transfer note')],
            ].map(([label, value, copyLabel, raw]) => (
              <div key={label} className="flex items-center justify-between gap-3 px-4 py-3">
                <span className="text-sm text-stone-500">{label}</span>
                <span className="flex items-center gap-2 text-right font-semibold">{value}
                  {copyLabel && <button className="rounded-full p-1.5 text-stone-500 hover:bg-stone-100" onClick={() => copy(raw ?? value, copyLabel)} aria-label={tr(`Sao chép ${copyLabel}`, `Copy ${copyLabel}`)}><Copy className="h-4 w-4" /></button>}</span>
              </div>
            ))}
          </div>
          <div className="flex gap-3 rounded-2xl bg-blue-50 p-4 text-sm text-blue-900">
            <Landmark className="h-5 w-5 shrink-0" />
            <p>{tr('Khi quét, app ngân hàng sẽ tự hiện', 'When scanned, your banking app fills in the')} <b>{tr('số tài khoản, số tiền và nội dung', 'account number, amount and note')}</b> {tr('như trên. Ở bản demo này bạn', 'shown above. In this demo you')} <b>{tr('không cần chuyển tiền thật', 'don\'t need to transfer real money')}</b> {tr('– chỉ cần kiểm tra thông tin rồi bấm nút bên dưới.', '– just check the details and press the button below.')}</p>
          </div>
          <button className="btn-primary w-full rounded-xl py-3.5 text-base" disabled={sending || left === 0} onClick={complete}>
            {sending && <Spinner className="h-4 w-4 text-white" />}<ShieldCheck className="h-5 w-5" />{tr('Hoàn thành thanh toán', 'I\'ve completed the payment')}
          </button>
          {left === 0 && <p className="text-center text-sm text-red-600">{tr('Đã hết thời gian giữ chỗ – vui lòng đặt lại.', 'The hold has expired – please book again.')}</p>}
        </div>
      </div>
    </div>
  )
}
