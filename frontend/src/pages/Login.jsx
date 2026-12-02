import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { useAuth } from '../context/AuthContext'
import { errorMessage } from '../api/client'
import { Spinner } from '../components/ui'
import AuthShell from '../components/AuthShell'
import { tr } from '../i18n'
import { roleLabel } from '../utils/format'

// Ô gợi ý tài khoản demo: ẩn mặc định, bật lại bằng VITE_SHOW_DEMO=true khi build
const SHOW_DEMO = import.meta.env.VITE_SHOW_DEMO === 'true'
const DEMO = () => [
  [tr('Khách thuê', 'Guest'), 'guest1@airbnb.local'], [tr('Chủ nhà', 'Host'), 'host1@airbnb.local'], [tr('Quản trị', 'Admin'), 'admin@airbnb.local'],
]

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ email: '', password: '' })
  const [loading, setLoading] = useState(false)
  const [roles, setRoles] = useState(null)   // email có nhiều tài khoản -> chọn vai trò

  const submit = async (e, role) => {
    e?.preventDefault()
    setLoading(true)
    try {
      const user = await login(form.email, form.password, role)
      toast.success(tr(`Xin chào, ${user.full_name}!`, `Welcome, ${user.full_name}!`))
      const from = location.state?.from
      const home = user.role === 'host' ? '/host' : user.role === 'admin' ? '/admin' : '/'
      navigate(from ? from.pathname + (from.search || '') : home, { replace: true })
    } catch (err) {
      const data = err.response?.data
      if (String(data?.code) === 'role_required') { setRoles(data.roles); return }
      toast.error(err.response?.status === 401 ? tr('Email hoặc mật khẩu không đúng.', 'Incorrect email or password.') : errorMessage(err))
    } finally { setLoading(false) }
  }

  return (
    <AuthShell>
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight">{tr('Chào mừng trở lại 👋', 'Welcome back 👋')}</h1>
        <p className="mt-2 text-stone-500">{tr('Đăng nhập để tiếp tục hành trình cùng StayHub', 'Log in to continue your journey with StayHub')}</p>
        <form onSubmit={submit} className="mt-6 space-y-4">
          <div><label className="label">Email</label>
            <input className="input" type="email" required value={form.email} onChange={(e) => { setRoles(null); setForm({ ...form, email: e.target.value }) }} /></div>
          <div><div className="flex items-center justify-between"><label className="label">{tr('Mật khẩu', 'Password')}</label>
            <Link to="/forgot-password" state={{ email: form.email }} className="mb-1.5 text-sm font-medium text-brand-600 hover:underline">{tr('Quên mật khẩu?', 'Forgot password?')}</Link></div>
            <input className="input" type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></div>
          <button className="btn-primary w-full py-3 text-base" disabled={loading}>{loading && <Spinner className="h-4 w-4 text-white" />}{tr('Đăng nhập', 'Log in')}</button>
          {roles && (
            <div className="rounded-xl border border-brand-200 bg-brand-50 p-3">
              <p className="mb-2 text-sm font-medium text-stone-800">{tr('Email này có nhiều tài khoản. Bạn muốn đăng nhập với vai trò nào?', 'This email has several accounts. Which one do you want to use?')}</p>
              <div className="flex flex-wrap gap-2">
                {roles.map((r) => (
                  <button key={r} type="button" disabled={loading} onClick={() => submit(null, r)} className="btn-outline rounded-full px-4 py-2">{roleLabel(r)}</button>
                ))}
              </div>
            </div>
          )}
        </form>
        <p className="mt-4 text-center text-sm text-stone-600">{tr('Chưa có tài khoản?', 'No account yet?')} <Link to="/register" className="font-semibold text-brand-600">{tr('Đăng ký', 'Sign up')}</Link></p>
        {SHOW_DEMO && (
        <div className="mt-6 rounded-xl bg-stone-100/70 p-4 text-xs text-stone-600">
          <p className="mb-2 font-semibold">{tr('Tài khoản demo (mật khẩu 123456)', 'Demo accounts (password 123456)')}</p>
          <div className="flex flex-wrap gap-2">
            {DEMO().map(([label, email]) => (
              <button key={email} type="button" className="rounded-full border border-stone-300 bg-white px-3 py-1 hover:border-stone-800"
                onClick={() => setForm({ email, password: '123456' })}>{label}</button>
            ))}
          </div>
        </div>
        )}
      </div>
    </AuthShell>
  )
}
