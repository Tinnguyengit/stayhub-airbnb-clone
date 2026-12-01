import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { useAuth } from '../context/AuthContext'
import { errorMessage } from '../api/client'
import { Spinner } from '../components/ui'
import AuthShell from '../components/AuthShell'

const DEMO = [
  ['Khách thuê', 'guest1@airbnb.local'], ['Chủ nhà', 'host1@airbnb.local'], ['Quản trị', 'admin@airbnb.local'],
]

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ email: '', password: '' })
  const [loading, setLoading] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      const user = await login(form.email, form.password)
      toast.success(`Xin chào, ${user.full_name}!`)
      const from = location.state?.from
      const home = user.role === 'host' ? '/host' : user.role === 'admin' ? '/admin' : '/'
      navigate(from ? from.pathname + (from.search || '') : home, { replace: true })
    } catch (err) {
      toast.error(err.response?.status === 401 ? 'Email hoặc mật khẩu không đúng.' : errorMessage(err))
    } finally { setLoading(false) }
  }

  return (
    <AuthShell>
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight">Chào mừng trở lại 👋</h1>
        <p className="mt-2 text-stone-500">Đăng nhập để tiếp tục hành trình cùng StayHub</p>
        <form onSubmit={submit} className="mt-6 space-y-4">
          <div><label className="label">Email</label>
            <input className="input" type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
          <div><div className="flex items-center justify-between"><label className="label">Mật khẩu</label>
            <Link to="/forgot-password" state={{ email: form.email }} className="mb-1.5 text-sm font-medium text-brand-600 hover:underline">Quên mật khẩu?</Link></div>
            <input className="input" type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></div>
          <button className="btn-primary w-full py-3 text-base" disabled={loading}>{loading && <Spinner className="h-4 w-4 text-white" />}Đăng nhập</button>
        </form>
        <p className="mt-4 text-center text-sm text-stone-600">Chưa có tài khoản? <Link to="/register" className="font-semibold text-brand-600">Đăng ký</Link></p>
        <div className="mt-6 rounded-xl bg-stone-100/70 p-4 text-xs text-stone-600">
          <p className="mb-2 font-semibold">Tài khoản demo (mật khẩu 123456)</p>
          <div className="flex flex-wrap gap-2">
            {DEMO.map(([label, email]) => (
              <button key={email} type="button" className="rounded-full border border-stone-300 bg-white px-3 py-1 hover:border-stone-800"
                onClick={() => setForm({ email, password: '123456' })}>{label}</button>
            ))}
          </div>
        </div>
      </div>
    </AuthShell>
  )
}
