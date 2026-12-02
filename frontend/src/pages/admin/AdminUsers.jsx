import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { Lock, Search, Unlock } from 'lucide-react'
import { adminApi } from '../../api/services'
import { errorMessage } from '../../api/client'
import { PageLoader, Pagination } from '../../components/ui'
import { formatDate } from '../../utils/format'

const ROLES = { guest: 'Khách thuê', host: 'Chủ nhà', admin: 'Quản trị viên' }

export default function AdminUsers() {
  const [q, setQ] = useState({ search: '', role: '', page: 1 })
  const [data, setData] = useState(null)
  const load = useCallback(() => adminApi.users(q).then(setData), [q])
  useEffect(() => { load() }, [load])
  const update = async (u, payload, msg) => { try { await adminApi.updateUser(u.id, payload); toast.success(msg); load() } catch (e) { toast.error(errorMessage(e)) } }

  return (
    <div>
      <h1 className="text-2xl font-bold">Quản lý người dùng</h1>
      <div className="mt-4 flex flex-wrap gap-2">
        <div className="relative flex-1"><Search className="absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
          <input className="input pl-9" placeholder="Tìm theo tên, email, SĐT..." value={q.search} onChange={(e) => setQ({ ...q, search: e.target.value, page: 1 })} /></div>
        <select className="input w-auto" value={q.role} onChange={(e) => setQ({ ...q, role: e.target.value, page: 1 })}>
          <option value="">Tất cả vai trò</option>{Object.entries(ROLES).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
      </div>
      {!data ? <PageLoader /> : (
        <div className="card mt-4 overflow-x-auto">
          <table className="w-full min-w-[760px] text-sm">
            <thead className="bg-stone-50/80 text-left text-[11px] font-semibold uppercase tracking-wider text-stone-500"><tr><th className="p-3">Người dùng</th><th className="p-3">SĐT</th><th className="p-3">Vai trò</th><th className="p-3">Ngày tham gia</th><th className="p-3">Trạng thái</th><th className="p-3 text-right">Thao tác</th></tr></thead>
            <tbody>
              {data.results.map((u) => (
                <tr key={u.id} className="border-t border-stone-100">
                  <td className="p-3"><p className="font-medium">{u.full_name}</p><p className="text-xs text-stone-500">{u.email}</p></td>
                  <td className="p-3">{u.phone || '—'}</td>
                  <td className="p-3">
                    <select className="rounded-md border border-stone-200 px-2 py-1 text-xs disabled:opacity-50" disabled={!!u.deleted_at} value={u.role} onChange={(e) => update(u, { role: e.target.value }, 'Đã đổi vai trò.')}>
                      {Object.entries(ROLES).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                    </select>
                  </td>
                  <td className="p-3">{formatDate(u.date_joined)}</td>
                  <td className="p-3">{u.deleted_at ? <span className="text-stone-500" title={`Chủ tài khoản đã tự xóa lúc ${formatDate(u.deleted_at)}`}>Đã xóa bởi chủ TK</span>
                    : u.is_active ? <span className="text-emerald-700">Hoạt động</span> : <span className="text-red-600">Đã khóa</span>}</td>
                  <td className="p-3 text-right">
                    {u.deleted_at ? <span className="text-xs text-stone-400">—</span> : (
                      <button className="btn-ghost px-2" onClick={() => update(u, { is_active: !u.is_active }, u.is_active ? 'Đã khóa tài khoản.' : 'Đã mở khóa.')}>
                        {u.is_active ? <><Lock className="h-4 w-4" />Khóa</> : <><Unlock className="h-4 w-4" />Mở khóa</>}
                      </button>)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data && <Pagination page={q.page} count={data.count} onChange={(page) => setQ({ ...q, page })} />}
    </div>
  )
}
