import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { ArrowLeft, KeyRound, MailCheck } from 'lucide-react'
import { authApi } from '../api/services'
import { errorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { Spinner } from '../components/ui'
import AuthShell from '../components/AuthShell'

/** Quên mật khẩu – bước 1 nhập email nhận mã 6 số, bước 2 nhập mã + mật khẩu mới. */
export default function ForgotPassword() {
  const location = useLocation()
  const navigate = useNavigate()
  const { login } = useAuth()
  const [step, setStep] = useState(1)
  const [email, setEmail] = useState(location.state?.email || '')
  const [code, setCode] = useState('')
  const [pw, setPw] = useState({ p1: '', p2: '' })
  const [info, setInfo] = useState(null)
  const [loading, setLoading] = useState(false)
  const [cooldown, setCooldown] = useState(0)

  useEffect(() => {
    if (!cooldown) return
    const t = setTimeout(() => setCooldown(cooldown - 1), 1000)
    return () => clearTimeout(t)
  }, [cooldown])

  const send = async (e) => {
    e?.preventDefault()
    setLoading(true)
    try {
      const r = await authApi.resetRequest(email)
      setInfo(r); setStep(2); setCooldown(60)
      toast.success('Đã gửi mã xác nhận')
    } catch (err) { toast.error(errorMessage(err)) } finally { setLoading(false) }
  }

  const confirm = async (e) => {
    e.preventDefault()
    if (pw.p1 !== pw.p2) return toast.error('Hai mật khẩu không khớp.')
    setLoading(true)
    try {
      await authApi.resetConfirm({ email, code, new_password: pw.p1 })
      toast.success('Đặt lại mật khẩu thành công!')
      try {
        const user = await login(email, pw.p1)
        navigate(user.role === 'host' ? '/host' : user.role === 'admin' ? '/admin' : '/', { replace: true })
      } catch { navigate('/login', { replace: true }) }
    } catch (err) { toast.error(errorMessage(err)) } finally { setLoading(false) }
  }

  return (
    <AuthShell>
      <div>
        <Link to="/login" className="mb-6 inline-flex items-center gap-1.5 text-sm text-stone-500 hover:text-stone-900"><ArrowLeft className="h-4 w-4" />Quay lại đăng nhập</Link>
        <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">{step === 1 ? <KeyRound className="h-6 w-6" /> : <MailCheck className="h-6 w-6" />}</span>
        <h1 className="mt-4 text-3xl font-extrabold tracking-tight">{step === 1 ? 'Quên mật khẩu?' : 'Nhập mã xác nhận'}</h1>
        <p className="mt-2 text-stone-500">
          {step === 1 ? 'Nhập email đã đăng ký, chúng tôi sẽ gửi mã gồm 6 chữ số để bạn đặt lại mật khẩu.'
            : <>Mã đã được gửi tới <b className="text-stone-800">{email}</b> và có hiệu lực trong 15 phút.</>}
        </p>

        {step === 1 ? (
          <form onSubmit={send} className="mt-6 space-y-4">
            <div><label className="label">Email</label>
              <input className="input" type="email" required autoFocus value={email} onChange={(e) => setEmail(e.target.value)} /></div>
            <button className="btn-primary w-full py-3 text-base" disabled={loading}>{loading && <Spinner className="h-4 w-4 text-white" />}Gửi mã xác nhận</button>
          </form>
        ) : (
          <form onSubmit={confirm} className="mt-6 space-y-4">
            {info?.demo_code && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
                <p className="font-semibold">Chế độ demo</p>
                <p>Máy chủ chưa cấu hình gửi email nên mã được hiển thị tại đây: <button type="button" className="font-mono text-base font-bold tracking-widest underline" onClick={() => setCode(info.demo_code)}>{info.demo_code}</button></p>
              </div>
            )}
            <div><label className="label">Mã xác nhận</label>
              <input className="input text-center font-mono text-2xl tracking-[0.5em]" inputMode="numeric" autoComplete="one-time-code" maxLength={6} required autoFocus
                placeholder="••••••" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} /></div>
            <div><label className="label">Mật khẩu mới</label>
              <input className="input" type="password" minLength={6} required autoComplete="new-password" value={pw.p1} onChange={(e) => setPw({ ...pw, p1: e.target.value })} /></div>
            <div><label className="label">Nhập lại mật khẩu mới</label>
              <input className="input" type="password" minLength={6} required autoComplete="new-password" value={pw.p2} onChange={(e) => setPw({ ...pw, p2: e.target.value })} /></div>
            <button className="btn-primary w-full py-3 text-base" disabled={loading || code.length !== 6}>{loading && <Spinner className="h-4 w-4 text-white" />}Đặt lại mật khẩu</button>
            <p className="text-center text-sm text-stone-600">Chưa nhận được mã?{' '}
              {cooldown ? <span className="text-stone-400">Gửi lại sau {cooldown}s</span>
                : <button type="button" className="font-semibold text-brand-600" onClick={send}>Gửi lại mã</button>}
              {' · '}<button type="button" className="font-semibold text-stone-700" onClick={() => { setStep(1); setCode('') }}>Đổi email</button></p>
          </form>
        )}
      </div>
    </AuthShell>
  )
}
