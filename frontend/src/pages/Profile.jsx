import { useState } from 'react'
import toast from 'react-hot-toast'
import { authApi } from '../api/services'
import { errorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'

const ROLE = { guest: 'Khách thuê', host: 'Chủ nhà', admin: 'Quản trị viên' }

export default function Profile() {
  const { user, setUser } = useAuth()
  const [form, setForm] = useState({ full_name: user.full_name, phone: user.phone || '', bio: user.bio || '' })
  const [pw, setPw] = useState({ old_password: '', new_password: '' })

  const save = async (e) => {
    e.preventDefault()
    try { setUser(await authApi.updateMe(form)); toast.success('Đã cập nhật thông tin.') } catch (err) { toast.error(errorMessage(err)) }
  }
  const changePw = async (e) => {
    e.preventDefault()
    try { await authApi.changePassword(pw); toast.success('Đã đổi mật khẩu.'); setPw({ old_password: '', new_password: '' }) } catch (err) { toast.error(errorMessage(err)) }
  }

  return (
    <div className="container-page max-w-3xl py-8">
      <h1 className="text-2xl font-bold">Tài khoản</h1>
      <p className="text-sm text-stone-500">{user.email} · {ROLE[user.role]}</p>
      <form onSubmit={save} className="card mt-6 space-y-4 p-6">
        <h2 className="font-semibold">Thông tin cá nhân</h2>
        <div><label className="label">Họ và tên</label><input className="input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
        <div><label className="label">Số điện thoại</label><input className="input" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></div>
        <div><label className="label">Giới thiệu</label><textarea className="input" rows={3} value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} /></div>
        <button className="btn-primary">Lưu thay đổi</button>
      </form>
      <form onSubmit={changePw} className="card mt-6 space-y-4 p-6">
        <h2 className="font-semibold">Đổi mật khẩu</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <div><label className="label">Mật khẩu hiện tại</label><input className="input" type="password" required value={pw.old_password} onChange={(e) => setPw({ ...pw, old_password: e.target.value })} /></div>
          <div><label className="label">Mật khẩu mới</label><input className="input" type="password" minLength={6} required value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} /></div>
        </div>
        <button className="btn-outline">Đổi mật khẩu</button>
      </form>
    </div>
  )
}
