import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { Building2, Luggage } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { authApi } from '../api/services'
import { errorMessage } from '../api/client'
import { Spinner } from '../components/ui'
import AuthShell from '../components/AuthShell'
import { tr } from '../i18n'

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ full_name: '', email: '', phone: '', password: '', confirm: '', role: 'guest' })
  const [loading, setLoading] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const [taken, setTaken] = useState({ email_taken: false, phone_taken: false })
  const roleName = form.role === 'host' ? tr('chủ nhà', 'host') : tr('khách thuê', 'guest')

  // Kiểm tra email / SĐT đã có tài khoản CÙNG vai trò chưa (chờ người dùng gõ xong 0,5 giây)
  useEffect(() => {
    const email = /\S+@\S+\.\S+/.test(form.email) ? form.email : ''
    const phone = form.phone.replace(/\D/g, '').length >= 9 ? form.phone : ''
    if (!email && !phone) { setTaken({ email_taken: false, phone_taken: false }); return }
    const t = setTimeout(() => {
      authApi.checkAvailability({ email, phone, role: form.role }).then(setTaken).catch(() => {})
    }, 500)
    return () => clearTimeout(t)
  }, [form.email, form.phone, form.role])
  const blocked = taken.email_taken || taken.phone_taken

  const submit = async (e) => {
    e.preventDefault()
    if (blocked) return toast.error(tr('Email hoặc số điện thoại đã được đăng ký cho loại tài khoản này.', 'This email or phone is already registered for this account type.'))
    if (form.password !== form.confirm) return toast.error(tr('Mật khẩu nhập lại không khớp.', 'Passwords do not match.'))
    setLoading(true)
    try {
      const { confirm: _c, ...payload } = form
      const user = await register(payload)
      toast.success(tr('Đăng ký thành công!', 'Account created!'))
      navigate(user.role === 'host' ? '/host' : '/')
    } catch (err) {
      toast.error(errorMessage(err))
    } finally { setLoading(false) }
  }

  return (
    <AuthShell>
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight">{tr('Tạo tài khoản', 'Create an account')}</h1>
        <p className="mt-2 text-stone-500">{tr('Miễn phí – chỉ mất chưa đầy một phút', 'Free – takes less than a minute')}</p>
        <form onSubmit={submit} className="mt-6 space-y-4">
          <div className="flex gap-3">
            <RoleCard current={form.role} onPick={(role) => setForm({ ...form, role })} value="guest" icon={Luggage} title={tr('Khách thuê', 'Guest')} desc={tr('Tìm và đặt chỗ ở', 'Find and book stays')} />
            <RoleCard current={form.role} onPick={(role) => setForm({ ...form, role })} value="host" icon={Building2} title={tr('Chủ nhà', 'Host')} desc={tr('Đăng phòng cho thuê', 'List your place')} />
          </div>
          <div><label className="label">{tr('Họ và tên', 'Full name')}</label><input className="input" required value={form.full_name} onChange={set('full_name')} /></div>
          <div><label className="label">Email</label><input className={`input ${taken.email_taken ? 'border-red-500' : ''}`} type="email" required value={form.email} onChange={set('email')} aria-invalid={taken.email_taken} />
            {taken.email_taken && <p className="mt-1 text-xs text-red-600">{tr(`Email này đã có tài khoản ${roleName}. Hãy đăng nhập hoặc dùng email khác.`, `This email already has a ${roleName} account. Log in or use another email.`)} <Link to="/login" className="font-semibold underline">{tr('Đăng nhập', 'Log in')}</Link></p>}</div>
          <div><label className="label">{tr('Số điện thoại', 'Phone number')}</label><input className={`input ${taken.phone_taken ? 'border-red-500' : ''}`} inputMode="tel" value={form.phone} onChange={set('phone')} aria-invalid={taken.phone_taken} />
            {taken.phone_taken && <p className="mt-1 text-xs text-red-600">{tr(`Số điện thoại này đã có tài khoản ${roleName}.`, `This phone number already has a ${roleName} account.`)}</p>}</div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="label">{tr('Mật khẩu', 'Password')}</label><input className="input" type="password" minLength={6} required value={form.password} onChange={set('password')} /></div>
            <div><label className="label">{tr('Nhập lại', 'Confirm')}</label><input className="input" type="password" required value={form.confirm} onChange={set('confirm')} /></div>
          </div>
          <p className="text-xs text-stone-500">{tr('Mỗi email / số điện thoại chỉ đăng ký được một tài khoản cho mỗi vai trò (có thể vừa là khách thuê vừa là chủ nhà).', 'Each email / phone can register one account per role (you can be both a guest and a host).')}</p>
          <button className="btn-primary w-full py-3 text-base" disabled={loading || blocked}>{loading && <Spinner className="h-4 w-4 text-white" />}{tr('Đăng ký', 'Sign up')}</button>
        </form>
        <p className="mt-4 text-center text-sm text-stone-600">{tr('Đã có tài khoản?', 'Already have an account?')} <Link to="/login" className="font-semibold text-brand-600">{tr('Đăng nhập', 'Log in')}</Link></p>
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
