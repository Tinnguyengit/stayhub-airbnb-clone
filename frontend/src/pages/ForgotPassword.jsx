import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { ArrowLeft, KeyRound, MailCheck } from 'lucide-react'
import { authApi } from '../api/services'
import { errorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { Spinner } from '../components/ui'
import AuthShell from '../components/AuthShell'
import { tr } from '../i18n'
import { roleLabel } from '../utils/format'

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
  const [roles, setRoles] = useState(null)
  const [role, setRole] = useState('')

  useEffect(() => {
    if (!cooldown) return
    const t = setTimeout(() => setCooldown(cooldown - 1), 1000)
    return () => clearTimeout(t)
  }, [cooldown])

  const send = async (e, pickRole) => {
    e?.preventDefault()
    const useRole = pickRole ?? role
    setLoading(true)
    try {
      const r = await authApi.resetRequest(email, useRole)
      if (pickRole) setRole(pickRole)
      setRoles(null)
      setInfo(r); setStep(2); setCooldown(60)
      toast.success(tr('Đã gửi mã xác nhận', 'Verification code sent'))
    } catch (err) {
      const data = err.response?.data
      if (String(data?.code) === 'role_required') { setRoles(data.roles); return }
      toast.error(errorMessage(err))
    } finally { setLoading(false) }
  }

  const confirm = async (e) => {
    e.preventDefault()
    if (pw.p1 !== pw.p2) return toast.error(tr('Hai mật khẩu không khớp.', 'Passwords do not match.'))
    setLoading(true)
    try {
      await authApi.resetConfirm({ email, code, new_password: pw.p1, ...(role ? { role } : {}) })
      toast.success(tr('Đặt lại mật khẩu thành công!', 'Password reset!'))
      try {
        const user = await login(email, pw.p1, role || undefined)
        navigate(user.role === 'host' ? '/host' : user.role === 'admin' ? '/admin' : '/', { replace: true })
      } catch { navigate('/login', { replace: true }) }
    } catch (err) { toast.error(errorMessage(err)) } finally { setLoading(false) }
  }

  return (
    <AuthShell>
      <div>
        <Link to="/login" className="mb-6 inline-flex items-center gap-1.5 text-sm text-stone-500 hover:text-stone-900"><ArrowLeft className="h-4 w-4" />{tr('Quay lại đăng nhập', 'Back to log in')}</Link>
        <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">{step === 1 ? <KeyRound className="h-6 w-6" /> : <MailCheck className="h-6 w-6" />}</span>
        <h1 className="mt-4 text-3xl font-extrabold tracking-tight">{step === 1 ? tr('Quên mật khẩu?', 'Forgot password?') : tr('Nhập mã xác nhận', 'Enter verification code')}</h1>
        <p className="mt-2 text-stone-500">
          {step === 1 ? tr('Nhập email đã đăng ký, chúng tôi sẽ gửi mã gồm 6 chữ số để bạn đặt lại mật khẩu.', 'Enter your registered email and we\'ll send a 6-digit code to reset your password.')
            : <>{tr('Mã đã được gửi tới', 'The code was sent to')} <b className="text-stone-800">{email}</b> {tr('và có hiệu lực trong 15 phút.', 'and is valid for 15 minutes.')}</>}
        </p>

        {step === 1 ? (
          <form onSubmit={send} className="mt-6 space-y-4">
            <div><label className="label">Email</label>
              <input className="input" type="email" required autoFocus value={email} onChange={(e) => { setEmail(e.target.value); setRoles(null); setRole('') }} /></div>
            <button className="btn-primary w-full py-3 text-base" disabled={loading}>{loading && <Spinner className="h-4 w-4 text-white" />}{tr('Gửi mã xác nhận', 'Send code')}</button>
            {roles && (
              <div className="rounded-xl border border-brand-200 bg-brand-50 p-3">
                <p className="mb-2 text-sm font-medium text-stone-800">{tr('Email này có nhiều tài khoản. Chọn tài khoản cần đặt lại mật khẩu:', 'This email has several accounts. Choose the one to reset:')}</p>
                <div className="flex flex-wrap gap-2">
                  {roles.map((r) => <button key={r} type="button" disabled={loading} onClick={() => send(null, r)} className="btn-outline rounded-full px-4 py-2">{roleLabel(r)}</button>)}
                </div>
              </div>
            )}
          </form>
        ) : (
          <form onSubmit={confirm} className="mt-6 space-y-4">
            {info?.demo_code && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
                <p className="font-semibold">{tr('Chế độ demo', 'Demo mode')}</p>
                <p>{tr('Máy chủ chưa cấu hình gửi email nên mã được hiển thị tại đây:', 'Email isn\'t configured on the server, so the code is shown here:')} <button type="button" className="font-mono text-base font-bold tracking-widest underline" onClick={() => setCode(info.demo_code)}>{info.demo_code}</button></p>
              </div>
            )}
            <div><label className="label">{tr('Mã xác nhận', 'Verification code')}</label>
              <input className="input text-center font-mono text-2xl tracking-[0.5em]" inputMode="numeric" autoComplete="one-time-code" maxLength={6} required autoFocus
                placeholder="••••••" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} /></div>
            <div><label className="label">{tr('Mật khẩu mới', 'New password')}</label>
              <input className="input" type="password" minLength={6} required autoComplete="new-password" value={pw.p1} onChange={(e) => setPw({ ...pw, p1: e.target.value })} /></div>
            <div><label className="label">{tr('Nhập lại mật khẩu mới', 'Confirm new password')}</label>
              <input className="input" type="password" minLength={6} required autoComplete="new-password" value={pw.p2} onChange={(e) => setPw({ ...pw, p2: e.target.value })} /></div>
            <button className="btn-primary w-full py-3 text-base" disabled={loading || code.length !== 6}>{loading && <Spinner className="h-4 w-4 text-white" />}{tr('Đặt lại mật khẩu', 'Reset password')}</button>
            <p className="text-center text-sm text-stone-600">{tr('Chưa nhận được mã?', 'Didn\'t get the code?')}{' '}
              {cooldown ? <span className="text-stone-400">{tr('Gửi lại sau', 'Resend in')} {cooldown}s</span>
                : <button type="button" className="font-semibold text-brand-600" onClick={send}>{tr('Gửi lại mã', 'Resend code')}</button>}
              {' · '}<button type="button" className="font-semibold text-stone-700" onClick={() => { setStep(1); setCode('') }}>{tr('Đổi email', 'Change email')}</button></p>
          </form>
        )}
      </div>
    </AuthShell>
  )
}
