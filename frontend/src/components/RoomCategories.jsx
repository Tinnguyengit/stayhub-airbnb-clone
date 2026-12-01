import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { BedDouble, DoorOpen, Pencil, Plus, Trash2, Users } from 'lucide-react'
import { hostApi } from '../api/services'
import { errorMessage } from '../api/client'
import { formatVND } from '../utils/format'
import { Modal, Spinner } from './ui'

export const KINDS = [['single', 'Phòng đơn'], ['double', 'Phòng đôi'], ['twin', 'Phòng 2 giường'], ['family', 'Phòng gia đình'],
  ['dorm', 'Giường tập thể'], ['suite', 'Suite / Căn hộ'], ['entire', 'Nguyên căn']]
const EMPTY = { name: '', kind: 'double', price_per_night: '', max_guests: 2, beds: '', area: '', is_active: true, unit_codes: 'P101, P102' }

/** Chủ nhà quản lý loại phòng (đơn, đôi, gia đình...) và danh sách số phòng cụ thể của căn hộ. */
export default function RoomCategories({ roomId, onChange }) {
  const [cats, setCats] = useState(null)
  const [editing, setEditing] = useState(null)
  const [saving, setSaving] = useState(false)
  const load = useCallback(() => hostApi.categories(roomId).then(setCats), [roomId])
  useEffect(() => { load() }, [load])

  const open = (c) => setEditing(c ? { ...c, area: c.area ?? '', unit_codes: c.units.filter((u) => u.is_active).map((u) => u.code).join(', ') } : { ...EMPTY })
  const set = (k) => (e) => setEditing({ ...editing, [k]: e.target.value })

  const save = async () => {
    const payload = { ...editing, room: roomId, area: editing.area || null,
      unit_codes: editing.unit_codes.split(/[,;\s]+/).map((x) => x.trim()).filter(Boolean) }
    delete payload.units
    setSaving(true)
    try {
      if (editing.id) await hostApi.updateCategory(editing.id, payload)
      else await hostApi.createCategory(payload)
      toast.success('Đã lưu loại phòng.')
      setEditing(null); load(); onChange?.()
    } catch (e) { toast.error(errorMessage(e)) } finally { setSaving(false) }
  }
  const remove = async (c) => {
    if (!window.confirm(`Xóa loại phòng “${c.name}”?`)) return
    try { await hostApi.deleteCategory(c.id); toast.success('Đã xóa.'); load(); onChange?.() } catch (e) { toast.error(errorMessage(e)) }
  }

  return (
    <div className="card p-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-semibold">Loại phòng & số phòng</h2>
          <p className="text-sm text-stone-500">Khách chọn loại phòng khi đặt; bạn xếp số phòng cụ thể cho khách sau khi có đơn.</p>
        </div>
        <button type="button" className="btn-outline" onClick={() => open(null)}><Plus className="h-4 w-4" />Thêm loại phòng</button>
      </div>
      {!cats ? <Spinner /> : (
        <div className="space-y-3">
          {cats.map((c) => (
            <div key={c.id} className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border p-4 ${c.is_active ? 'border-stone-200' : 'border-dashed border-stone-300 opacity-60'}`}>
              <div>
                <p className="font-semibold">{c.name} <span className="ml-1 rounded-full bg-stone-100 px-2 py-0.5 text-xs font-medium text-stone-600">{c.kind_display}</span>{!c.is_active && <span className="ml-2 text-xs text-red-600">Ngừng bán</span>}</p>
                <p className="mt-1 flex flex-wrap gap-x-4 text-sm text-stone-500">
                  <span className="flex items-center gap-1"><Users className="h-4 w-4" />{c.max_guests} khách</span>
                  {c.beds && <span className="flex items-center gap-1"><BedDouble className="h-4 w-4" />{c.beds}</span>}
                  <span className="flex items-center gap-1"><DoorOpen className="h-4 w-4" />{c.units.filter((u) => u.is_active).map((u) => u.code).join(', ')}</span>
                </p>
              </div>
              <div className="flex items-center gap-2">
                <span className="font-bold">{formatVND(c.price_per_night)}</span>
                <button type="button" className="rounded-full p-2 hover:bg-stone-100" onClick={() => open(c)} aria-label="Sửa"><Pencil className="h-4 w-4" /></button>
                <button type="button" className="rounded-full p-2 text-red-600 hover:bg-red-50" onClick={() => remove(c)} aria-label="Xóa"><Trash2 className="h-4 w-4" /></button>
              </div>
            </div>
          ))}
        </div>
      )}
      <Modal open={!!editing} onClose={() => setEditing(null)} title={editing?.id ? 'Sửa loại phòng' : 'Thêm loại phòng'} wide
        footer={<><button type="button" className="btn-ghost" onClick={() => setEditing(null)}>Hủy</button><button type="button" className="btn-primary" disabled={saving} onClick={save}>{saving && <Spinner className="h-4 w-4 text-white" />}Lưu</button></>}>
        {editing && (
          <div className="grid gap-4 sm:grid-cols-2">
            <div><label className="label">Tên loại phòng *</label><input className="input" value={editing.name} onChange={set('name')} placeholder="VD: Phòng đôi hướng biển" /></div>
            <div><label className="label">Kiểu phòng</label><select className="input" value={editing.kind} onChange={set('kind')}>{KINDS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></div>
            <div><label className="label">Giá / đêm (VND) *</label><input className="input" type="number" min="1" value={editing.price_per_night} onChange={set('price_per_night')} /></div>
            <div><label className="label">Sức chứa (khách)</label><input className="input" type="number" min="1" value={editing.max_guests} onChange={set('max_guests')} /></div>
            <div><label className="label">Giường</label><input className="input" value={editing.beds} onChange={set('beds')} placeholder="VD: 1 giường đôi" /></div>
            <div><label className="label">Diện tích (m²)</label><input className="input" type="number" min="1" value={editing.area} onChange={set('area')} /></div>
            <div className="sm:col-span-2"><label className="label">Số phòng cụ thể (cách nhau bởi dấu phẩy) *</label><input className="input" value={editing.unit_codes} onChange={set('unit_codes')} placeholder="P101, P102, P103" />
              <p className="mt-1 text-xs text-stone-500">Số lượng phòng = số mã phòng. Phòng đã có lịch sử đặt sẽ chỉ ngừng bán khi bị bỏ khỏi danh sách.</p></div>
            <label className="flex items-center gap-2 text-sm sm:col-span-2"><input type="checkbox" className="h-4 w-4 accent-brand-600" checked={editing.is_active} onChange={(e) => setEditing({ ...editing, is_active: e.target.checked })} />Đang mở bán</label>
          </div>
        )}
      </Modal>
    </div>
  )
}
