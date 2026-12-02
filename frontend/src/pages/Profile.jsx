import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { AlertTriangle, Trash2 } from 'lucide-react'
import { authApi } from '../api/services'
import { errorMessage, tokenStore } from '../api/client'
import { Modal, Spinner } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { tr } from '../i18n'

const ROLE = { get guest() { return tr('Khách thuê', 'Guest') }, get host() { return tr('Chủ nhà', 'Host') }, get admin() { return tr('Quản trị viên', 'Administrator') } }

export default function Profile() {
  const { user, setUser } = useAuth()
  const [form, setForm] = useState({ full_name: user.full_name, phone: user.phone || '', bio: user.bio || '' })
  const [pw, setPw] = useState({ old_password: '', new_password: '' })
  const navigate = useNavigate()
  const [del, setDel] = useState(null)          // null = đóng hộp thoại; { password, agree }
  const [deleting, setDeleting] = useState(false)

  const deleteAccount = async (e) => {
    e.preventDefault()
    setDeleting(true)
    try {
      await authApi.deleteAccount(del.password)
      tokenStore.clear(); setUser(null)
      await new Promise((r) => setTimeout(r, 50))   // để trang được bảo vệ xử lý xong rồi mới về trang chủ
      navigate('/', { replace: true })
      toast.success(tr('Tài khoản của bạn đã được xóa.', 'Your account has been deleted.'))
    } catch (err) { toast.error(errorMessage(err)) } finally { setDeleting(false) }
  }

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

      {user.role !== 'admin' && (
        <div className="card mt-6 border-red-200 p-6" data-testid="danger-zone">
          <h2 className="font-semibold text-red-700">{tr('Xóa tài khoản', 'Delete account')}</h2>
          <p className="mt-1 text-sm text-stone-600">
            {tr('Xóa vĩnh viễn tài khoản này. Thông tin cá nhân bị xóa và không thể khôi phục; lịch sử đặt phòng, thanh toán (nếu có) được giữ ở dạng ẩn danh để đối soát.',
              'Permanently delete this account. Your personal data is removed and cannot be restored; past bookings and payments (if any) are kept anonymously for accounting.')}
            {user.role === 'host' && tr(' Mọi căn hộ của bạn sẽ bị ẩn.', ' All your listings will be hidden.')}
          </p>
          <button type="button" className="btn-danger mt-4" onClick={() => setDel({ password: '', agree: false })}><Trash2 className="h-4 w-4" />{tr('Xóa tài khoản', 'Delete account')}</button>
        </div>
      )}

      <Modal open={!!del} onClose={() => !deleting && setDel(null)} title={tr('Xóa tài khoản vĩnh viễn?', 'Delete account permanently?')}
        footer={<div className="flex w-full flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <button type="button" className="btn-ghost" onClick={() => setDel(null)} disabled={deleting}>{tr('Hủy', 'Cancel')}</button>
          <button type="submit" form="delete-account-form" className="btn bg-red-600 text-white hover:bg-red-700 disabled:opacity-40" disabled={!del?.password || !del?.agree || deleting}>
            {deleting && <Spinner className="h-4 w-4 text-white" />}{tr('Xóa tài khoản', 'Delete account')}</button>
        </div>}>
        {del && (
          <form id="delete-account-form" onSubmit={deleteAccount} className="space-y-4 text-sm">
            <div className="flex gap-3 rounded-xl bg-red-50 p-3 text-red-800">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
              <p>{tr(`Tài khoản ${user.email} (${ROLE[user.role]}) sẽ bị xóa và không thể đăng nhập lại. Nếu còn đơn đặt phòng đang hoạt động, bạn cần hủy hoặc hoàn tất trước.`,
                `The account ${user.email} (${ROLE[user.role]}) will be deleted and can no longer sign in. Active bookings must be cancelled or completed first.`)}</p>
            </div>
            <div><label className="label">{tr('Nhập mật khẩu để xác nhận', 'Enter your password to confirm')}</label>
              <input className="input" type="password" autoComplete="current-password" autoFocus value={del.password} onChange={(e) => setDel({ ...del, password: e.target.value })} /></div>
            <label className="flex items-start gap-2">
              <input type="checkbox" className="mt-1" checked={del.agree} onChange={(e) => setDel({ ...del, agree: e.target.checked })} />
              <span>{tr('Tôi hiểu việc xóa tài khoản không thể hoàn tác.', 'I understand this cannot be undone.')}</span>
            </label>
          </form>
        )}
      </Modal>
    </div>
  )
}
