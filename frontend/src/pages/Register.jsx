import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { Building2, Luggage } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { errorMessage } from '../api/client'
import { Spinner } from '../components/ui'
import AuthShell from '../components/AuthShell'

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ full_name: '', email: '', phone: '', password: '', confirm: '', role: 'guest' })
  const [loading, setLoading] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    if (form.password !== form.confirm) return toast.error('Mật khẩu nhập lại không khớp.')
    setLoading(true)
    try {
      const { confirm: _c, ...payload } = form
      const user = await register(payload)
      toast.success('Đăng ký thành công!')
      navigate(user.role === 'host' ? '/host' : '/')
    } catch (err) {
      toast.error(errorMessage(err))
    } finally { setLoading(false) }
  }

  return (
    <AuthShell>
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight">Tạo tài khoản</h1>
        <p className="mt-2 text-stone-500">Miễn phí – chỉ mất chưa đầy một phút</p>
        <form onSubmit={submit} className="mt-6 space-y-4">
          <div className="flex gap-3">
            <RoleCard current={form.role} onPick={(role) => setForm({ ...form, role })} value="guest" icon={Luggage} title="Khách thuê" desc="Tìm và đặt chỗ ở" />
            <RoleCard current={form.role} onPick={(role) => setForm({ ...form, role })} value="host" icon={Building2} title="Chủ nhà" desc="Đăng phòng cho thuê" />
          </div>
          <div><label className="label">Họ và tên</label><input className="input" required value={form.full_name} onChange={set('full_name')} /></div>
          <div><label className="label">Email</label><input className="input" type="email" required value={form.email} onChange={set('email')} /></div>
          <div><label className="label">Số điện thoại</label><input className="input" value={form.phone} onChange={set('phone')} /></div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="label">Mật khẩu</label><input className="input" type="password" minLength={6} required value={form.password} onChange={set('password')} /></div>
            <div><label className="label">Nhập lại</label><input className="input" type="password" required value={form.confirm} onChange={set('confirm')} /></div>
          </div>
          <button className="btn-primary w-full py-3 text-base" disabled={loading}>{loading && <Spinner className="h-4 w-4 text-white" />}Đăng ký</button>
        </form>
        <p className="mt-4 text-center text-sm text-stone-600">Đã có tài khoản? <Link to="/login" className="font-semibold text-brand-600">Đăng nhập</Link></p>
      </div>
    </AuthShell>
  )
}

function RoleCard({ value, current, onPick, icon: Icon, title, desc }) {
  return (
    <button type="button" onClick={() => onPick(value)}
      className={`flex flex-1 flex-col items-start rounded-xl border p-3 text-left ${current === value ? 'border-stone-900 ring-1 ring-stone-900' : 'border-stone-300'}`}>
      <Icon className="mb-1 h-5 w-5" /><span className="text-sm font-semibold">{title}</span><span className="text-xs text-stone-500">{desc}</span>
    </button>
  )
}
