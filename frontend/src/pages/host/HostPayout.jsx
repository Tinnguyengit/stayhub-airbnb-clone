import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import QRCode from 'qrcode'
import toast from 'react-hot-toast'
import { CheckCircle2, CreditCard, Info, Landmark } from 'lucide-react'
import { hostApi, paymentApi } from '../../api/services'
import { errorMessage } from '../../api/client'
import { PageLoader, Spinner } from '../../components/ui'
import { buildPayload } from '../../utils/vietqr'

/** Chủ nhà khai báo tài khoản ngân hàng (nhận chuyển khoản VietQR) và VNPay riêng. */
export default function HostPayout() {
  const [form, setForm] = useState(null)
  const [banks, setBanks] = useState([])
  const [saving, setSaving] = useState(false)
  const [preview, setPreview] = useState('')

  useEffect(() => {
    hostApi.payout().then((p) => setForm({ ...p, vnpay_hash_secret: '' }))
    paymentApi.banks().then(setBanks)
  }, [])

  // Xem trước mã QR tĩnh (chưa có số tiền) của tài khoản
  useEffect(() => {
    if (!form?.bank_configured) { setPreview(''); return }
    QRCode.toDataURL(buildPayload(form.bank_bin, form.account_no), { width: 300, margin: 1 }).then(setPreview)
  }, [form?.bank_configured, form?.bank_bin, form?.account_no])

  if (!form) return <PageLoader />
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const save = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const p = await hostApi.savePayout({
        bank_bin: form.bank_bin, account_no: form.account_no, account_name: form.account_name,
        vnpay_tmn_code: form.vnpay_tmn_code, vnpay_hash_secret: form.vnpay_hash_secret,
      })
      setForm({ ...p, vnpay_hash_secret: '' })
      toast.success('Đã lưu thông tin nhận tiền.')
    } catch (err) { toast.error(errorMessage(err)) } finally { setSaving(false) }
  }

  return (
    <form onSubmit={save} className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Nhận thanh toán</h1>
          <p className="text-sm text-stone-500">Tài khoản nhận tiền của bạn. Bật/tắt từng phương án cho mỗi căn hộ ở trang <Link to="/host/rooms" className="text-brand-600 underline">Phòng của tôi</Link>.</p>
        </div>
        <button className="btn-primary" disabled={saving}>{saving && <Spinner className="h-4 w-4 text-white" />}Lưu thay đổi</button>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1fr_320px]">
        <div className="card space-y-4 p-6">
          <h2 className="flex items-center gap-2 font-semibold"><Landmark className="h-5 w-5 text-brand-600" />Tài khoản ngân hàng (VietQR)
            {form.bank_configured && <span className="flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700"><CheckCircle2 className="h-3.5 w-3.5" />Đã cấu hình</span>}</h2>
          <p className="text-sm text-stone-500">Khách chọn “Chuyển khoản ngân hàng” sẽ nhận mã VietQR có sẵn số tiền và nội dung; quét bằng bất kỳ app ngân hàng nào.</p>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2"><label className="label">Ngân hàng</label>
              <select className="input" value={form.bank_bin} onChange={set('bank_bin')}>
                <option value="">— Chọn ngân hàng —</option>
                {banks.map((b) => <option key={b.bin} value={b.bin}>{b.name} ({b.code})</option>)}
              </select></div>
            <div><label className="label">Số tài khoản</label><input className="input" inputMode="numeric" value={form.account_no} onChange={set('account_no')} placeholder="VD: 1023456789" /></div>
            <div><label className="label">Tên chủ tài khoản</label><input className="input uppercase" value={form.account_name} onChange={set('account_name')} placeholder="NGUYEN VAN A" /></div>
          </div>
        </div>
        <div className="card flex flex-col items-center justify-center p-6 text-center">
          {preview ? <><img src={preview} alt="QR tài khoản" className="w-48 rounded-xl" /><p className="mt-2 text-xs text-stone-500">Mã QR tài khoản (khi khách đặt phòng, mã sẽ kèm số tiền và nội dung)</p></>
            : <p className="text-sm text-stone-500">Lưu thông tin ngân hàng để xem trước mã QR.</p>}
        </div>
      </div>

      <div className="card space-y-4 p-6">
        <h2 className="flex items-center gap-2 font-semibold"><CreditCard className="h-5 w-5 text-brand-600" />VNPay của bạn
          {form.vnpay_configured && <span className="flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700"><CheckCircle2 className="h-3.5 w-3.5" />Đã cấu hình</span>}</h2>
        <p className="rounded-lg bg-amber-50 p-2 text-sm text-amber-800">Thanh toán VNPay đang tạm ngưng trên toàn hệ thống – khách hiện chỉ thanh toán bằng chuyển khoản ngân hàng. Thông tin VNPay của bạn vẫn được lưu để dùng lại sau.</p>
        <p className="text-sm text-stone-500">Nhập Terminal ID (TMN code) và chuỗi bí mật (hash secret) do VNPay cấp – đăng ký thử nghiệm miễn phí tại sandbox.vnpayment.vn. Để trống, hệ thống dùng cổng VNPay mô phỏng.</p>
        <div className="grid gap-4 sm:grid-cols-2">
          <div><label className="label">TMN code</label><input className="input" value={form.vnpay_tmn_code} onChange={set('vnpay_tmn_code')} placeholder="VD: 2QXUI4J4" /></div>
          <div><label className="label">Hash secret</label><input className="input" type="password" autoComplete="new-password" value={form.vnpay_hash_secret} onChange={set('vnpay_hash_secret')} placeholder={form.vnpay_configured ? '•••••• (để trống = giữ nguyên)' : 'Chuỗi bí mật'} /></div>
        </div>
        <p className="flex gap-2 rounded-xl bg-stone-50 p-3 text-xs text-stone-600"><Info className="h-4 w-4 shrink-0" />Chuỗi bí mật chỉ dùng để ký và xác minh giao dịch ở máy chủ, không bao giờ hiển thị lại trên giao diện.</p>
      </div>
    </form>
  )
}
