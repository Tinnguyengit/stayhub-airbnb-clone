import { useState } from 'react'
import toast from 'react-hot-toast'
import { authApi } from '../api/services'
import { errorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { tr } from '../i18n'

const ROLE = { get guest() { return tr('Khách thuê', 'Guest') }, get host() { return tr('Chủ nhà', 'Host') }, get admin() { return tr('Quản trị viên', 'Administrator') } }

export default function Profile() {
  const { user, setUser } = useAuth()
  const [form, setForm] = useState({ full_name: user.full_name, phone: user.phone || '', bio: user.bio || '' })
  const [pw, setPw] = useState({ old_password: '', new_password: '' })

  const save = async (e) => {
    e.preventDefault()
    try { setUser(await authApi.updateMe(form)); toast.success(tr('Đã cập nhật thông tin.', 'Profile updated.')) } catch (err) { toast.error(errorMessage(err)) }
  }
  const changePw = async (e) => {
    e.preventDefault()
    try { await authApi.changePassword(pw); toast.success(tr('Đã đổi mật khẩu.', 'Password changed.')); setPw({ old_password: '', new_password: '' }) } catch (err) { toast.error(errorMessage(err)) }
  }

  return (
    <div className="container-page max-w-3xl py-8">
      <h1 className="text-2xl font-bold">{tr('Tài khoản', 'Account')}</h1>
      <p className="text-sm text-stone-500">{user.email} · {ROLE[user.role]}</p>
      <form onSubmit={save} className="card mt-6 space-y-4 p-6">
        <h2 className="font-semibold">{tr('Thông tin cá nhân', 'Personal information')}</h2>
        <div><label className="label">{tr('Họ và tên', 'Full name')}</label><input className="input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
        <div><label className="label">{tr('Số điện thoại', 'Phone number')}</label><input className="input" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></div>
        <div><label className="label">{tr('Giới thiệu', 'About')}</label><textarea className="input" rows={3} value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} /></div>
        <button className="btn-primary">{tr('Lưu thay đổi', 'Save changes')}</button>
      </form>
      <form onSubmit={changePw} className="card mt-6 space-y-4 p-6">
        <h2 className="font-semibold">{tr('Đổi mật khẩu', 'Change password')}</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <div><label className="label">{tr('Mật khẩu hiện tại', 'Current password')}</label><input className="input" type="password" required value={pw.old_password} onChange={(e) => setPw({ ...pw, old_password: e.target.value })} /></div>
          <div><label className="label">{tr('Mật khẩu mới', 'New password')}</label><input className="input" type="password" minLength={6} required value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} /></div>
        </div>
        <button className="btn-outline">{tr('Đổi mật khẩu', 'Change password')}</button>
      </form>
    </div>
  )
}
