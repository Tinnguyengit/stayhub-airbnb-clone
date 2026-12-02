import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { BedDouble, Check, DoorOpen, Eye, ImagePlus, Pencil, Plus, Receipt, Trash2, Users, X } from 'lucide-react'
import { hostApi } from '../api/services'
import { errorMessage } from '../api/client'
import { formatVND } from '../utils/format'
import { Modal, Spinner } from './ui'

export const KINDS = [['single', 'Phòng đơn'], ['double', 'Phòng đôi'], ['twin', 'Phòng 2 giường'], ['family', 'Phòng gia đình'],
  ['dorm', 'Giường tập thể'], ['suite', 'Suite / Căn hộ'], ['entire', 'Nguyên căn']]

// Gợi ý sẵn để chủ nhà tích nhanh (có thể thêm mục riêng)
export const BATHROOM_PRESETS = ['Phòng tắm riêng', 'Bồn tắm', 'Vòi sen', 'Nhà vệ sinh', 'Khăn tắm', 'Đồ vệ sinh cá nhân miễn phí',
  'Dép lê', 'Máy sấy tóc', 'Áo choàng tắm', 'Giấy vệ sinh']
export const AMENITY_PRESETS = ['Máy điều hòa', 'WiFi miễn phí', 'TV màn hình phẳng', 'Kênh truyền hình vệ tinh', 'Minibar', 'Ấm đun nước điện',
  'Két an toàn', 'Bàn làm việc', 'Khu vực ghế ngồi', 'Tủ quần áo', 'Ổ cắm gần giường', 'Điện thoại', 'Dịch vụ báo thức',
  'Ban công', 'Bếp nhỏ', 'Tủ lạnh', 'Máy giặt', 'Thang máy', 'Phù hợp người đi xe lăn', 'Cách âm']
export const VIEW_PRESETS = ['Nhìn ra thành phố', 'Nhìn ra biển', 'Nhìn ra núi', 'Nhìn ra hồ', 'Nhìn ra sông', 'Nhìn ra vườn', 'Nhìn ra hồ bơi', 'Nhìn ra phố']

const EMPTY = { name: '', kind: 'double', price_per_night: '', tax_rate: 0, extra_fee: 0, max_guests: 2, beds: '', area: '', is_active: true,
  unit_codes: 'P101, P102', description: '', view: '', bathroom_items: [], room_amenities: [], smoking_allowed: false,
  weekend_rate: 0, occupancy_prices: {} }

/** Chọn nhiều mục: tích các gợi ý có sẵn hoặc gõ thêm mục riêng. */
function ItemPicker({ label, presets, value, onChange, testid }) {
  const [custom, setCustom] = useState('')
  const toggle = (x) => onChange(value.includes(x) ? value.filter((v) => v !== x) : [...value, x])
  const add = () => { const x = custom.trim(); if (x && !value.includes(x)) onChange([...value, x]); setCustom('') }
  const extras = value.filter((v) => !presets.includes(v))
  return (
    <div className="sm:col-span-2" data-testid={testid}>
      <label className="label">{label} <span className="font-normal text-stone-400">({value.length} mục)</span></label>
      <div className="flex flex-wrap gap-2">
        {[...presets, ...extras].map((x) => {
          const on = value.includes(x)
          return (
            <button key={x} type="button" onClick={() => toggle(x)} aria-pressed={on}
              className={`inline-flex items-center gap-1 rounded-full border px-3 py-1 text-xs font-medium transition ${on ? 'border-stone-900 bg-stone-900 text-white' : 'border-stone-200 text-stone-600 hover:border-stone-500'}`}>
              {on && <Check className="h-3 w-3" />}{x}
            </button>
          )
        })}
      </div>
      <div className="mt-2 flex gap-2">
        <input className="input py-2" value={custom} maxLength={60} placeholder="Thêm mục khác…" onChange={(e) => setCustom(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add() } }} />
        <button type="button" className="btn-outline shrink-0 rounded-xl" onClick={add} disabled={!custom.trim()}><Plus className="h-4 w-4" />Thêm</button>
      </div>
    </div>
  )
}

/** Chủ nhà quản lý loại phòng (đơn, đôi, gia đình...), số phòng cụ thể, giá – thuế – phí và thông tin chi tiết của từng loại. */
export default function RoomCategories({ roomId, onChange }) {
  const [cats, setCats] = useState(null)
  const [editing, setEditing] = useState(null)
  const [saving, setSaving] = useState(false)
  const [files, setFiles] = useState([])        // ảnh mới chọn cho loại phòng đang sửa
  const load = useCallback(() => hostApi.categories(roomId).then(setCats), [roomId])
  useEffect(() => { load() }, [load])

  const open = (c) => setFiles([]) || setEditing(c ? { ...EMPTY, ...c, area: c.area ?? '', bathroom_items: c.bathroom_items || [], room_amenities: c.room_amenities || [], occupancy_prices: c.occupancy_prices || {},
    unit_codes: c.units.filter((u) => u.is_active).map((u) => u.code).join(', ') } : { ...EMPTY })
  const set = (k) => (e) => setEditing({ ...editing, [k]: e.target.value })

  const save = async () => {
    const payload = { ...editing, room: roomId, area: editing.area || null, tax_rate: editing.tax_rate || 0, extra_fee: editing.extra_fee || 0, weekend_rate: editing.weekend_rate || 0,
      occupancy_prices: Object.fromEntries(Object.entries(editing.occupancy_prices || {}).filter(([n, v]) => v && Number(n) < Number(editing.max_guests))),
      unit_codes: editing.unit_codes.split(/[,;\s]+/).map((x) => x.trim()).filter(Boolean) }
    delete payload.units
    delete payload.images
    setSaving(true)
    try {
      const saved = editing.id ? await hostApi.updateCategory(editing.id, payload) : await hostApi.createCategory(payload)
      if (files.length) await hostApi.uploadCategoryImages(saved.id, files)
      toast.success('Đã lưu loại phòng.')
      setEditing(null); setFiles([]); load(); onChange?.()
    } catch (e) { toast.error(errorMessage(e)) } finally { setSaving(false) }
  }
  const remove = async (c) => {
    if (!window.confirm(`Xóa loại phòng “${c.name}”?`)) return
    try { await hostApi.deleteCategory(c.id); toast.success('Đã xóa.'); load(); onChange?.() } catch (e) { toast.error(errorMessage(e)) }
  }
  const removeImage = async (img) => {
    try { await hostApi.deleteCategoryImage(editing.id, img.id); setEditing({ ...editing, images: editing.images.filter((x) => x.id !== img.id) }); load() }
    catch (e) { toast.error(errorMessage(e)) }
  }
  const preview = editing ? (() => {
    const p = Number(editing.price_per_night) || 0
    const tax = Math.round(p * (Number(editing.tax_rate) || 0) / 100)
    return { p, tax, fee: Number(editing.extra_fee) || 0, total: p + tax + (Number(editing.extra_fee) || 0) }
  })() : null

  return (
    <div className="card p-6" id="room-categories">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-semibold">Loại phòng, giá, thuế & phí</h2>
          <p className="text-sm text-stone-500">Mỗi loại phòng có giá, thuế, phí và thông tin chi tiết riêng. Khách chọn loại phòng khi đặt; bạn xếp số phòng cụ thể sau khi có đơn.</p>
        </div>
        <button type="button" className="btn-outline" onClick={() => open(null)}><Plus className="h-4 w-4" />Thêm loại phòng</button>
      </div>
      {!cats ? <Spinner /> : (
        <div className="space-y-3">
          {cats.map((c) => (
            <div key={c.id} className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border p-4 ${c.is_active ? 'border-stone-200' : 'border-dashed border-stone-300 opacity-60'}`}>
              {c.images?.[0] && <img src={c.images[0].image} alt="" className="h-16 w-20 shrink-0 rounded-xl object-cover" />}
              <div className="min-w-0 flex-1">
                <p className="font-semibold">{c.name} <span className="ml-1 rounded-full bg-stone-100 px-2 py-0.5 text-xs font-medium text-stone-600">{c.kind_display}</span>{!c.is_active && <span className="ml-2 text-xs text-red-600">Ngừng bán</span>}</p>
                <p className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-sm text-stone-500">
                  <span className="flex items-center gap-1"><Users className="h-4 w-4" />{c.max_guests} khách</span>
                  {c.beds && <span className="flex items-center gap-1"><BedDouble className="h-4 w-4" />{c.beds}</span>}
                  {c.view && <span className="flex items-center gap-1"><Eye className="h-4 w-4" />{c.view}</span>}
                  <span className="flex items-center gap-1"><DoorOpen className="h-4 w-4" />{c.units.filter((u) => u.is_active).map((u) => u.code).join(', ')}</span>
                </p>
                <p className="mt-1 flex items-center gap-1 text-xs text-stone-500"><Receipt className="h-3.5 w-3.5" />
                  Thuế {Number(c.tax_rate)}% · Phí {formatVND(c.extra_fee)}/đêm{Number(c.weekend_rate) > 0 && ` · Cuối tuần +${Number(c.weekend_rate)}%`}{Object.keys(c.occupancy_prices || {}).length > 0 && ` · ${Object.keys(c.occupancy_prices).length} mức giá theo số khách`} · {(c.room_amenities?.length || 0) + (c.bathroom_items?.length || 0)} tiện nghi · {c.images?.length || 0} ảnh
                  {!c.description && <span className="ml-1 text-amber-600">· chưa có mô tả</span>}</p>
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
          <div className="grid gap-4 sm:grid-cols-2" data-testid="category-form">
            <div><label className="label">Tên loại phòng *</label><input className="input" value={editing.name} onChange={set('name')} placeholder="VD: Phòng Premier 2 giường đơn nhìn ra bầu trời" /></div>
            <div><label className="label">Kiểu phòng</label><select className="input" value={editing.kind} onChange={set('kind')}>{KINDS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></div>

            <div className="rounded-2xl border border-stone-200 p-4 sm:col-span-2">
              <p className="mb-3 text-sm font-semibold">Giá, thuế & phí</p>
              <div className="grid gap-3 sm:grid-cols-3">
                <div><label className="label">Giá / đêm (VND) *</label><input className="input" type="number" min="1" value={editing.price_per_night} onChange={set('price_per_night')} /></div>
                <div><label className="label">Thuế (%)</label><input className="input" type="number" min="0" max="100" step="0.1" value={editing.tax_rate} onChange={set('tax_rate')} placeholder="VD: 8" /></div>
                <div><label className="label">Phí / đêm / phòng (VND)</label><input className="input" type="number" min="0" step="1000" value={editing.extra_fee} onChange={set('extra_fee')} placeholder="VD: 50000" /></div>
              </div>
              <div className="mt-3 grid gap-3 sm:grid-cols-3">
                <div><label className="label">Cuối tuần (thứ 6, thứ 7) tăng (%)</label><input className="input" type="number" min="0" max="500" step="1" value={editing.weekend_rate} onChange={set('weekend_rate')} placeholder="VD: 20" data-testid="weekend-rate" /></div>
                <div className="sm:col-span-2">
                  <label className="label">Giá / đêm theo số khách <span className="font-normal text-stone-400">(bỏ trống = giá chuẩn)</span></label>
                  <div className="flex flex-wrap gap-2" data-testid="occupancy-prices">
                    {Array.from({ length: Math.max(0, Math.min(Number(editing.max_guests) || 1, 8) - 1) }, (_, i) => i + 1).map((n) => (
                      <label key={n} className="flex items-center gap-1.5 rounded-xl border border-stone-200 px-2 py-1 text-xs">
                        <span className="whitespace-nowrap">{n} khách</span>
                        <input className="w-28 rounded-lg border border-stone-200 px-2 py-1 text-sm" type="number" min="1" step="1000" placeholder={String(editing.price_per_night || '')}
                          value={editing.occupancy_prices?.[n] ?? ''} onChange={(e) => setEditing({ ...editing, occupancy_prices: { ...editing.occupancy_prices, [n]: e.target.value } })} />
                      </label>
                    ))}
                    <span className="flex items-center rounded-xl bg-stone-50 px-2 py-1 text-xs text-stone-500">{editing.max_guests} khách = giá chuẩn</span>
                  </div>
                </div>
              </div>
              <p className="mt-2 text-xs text-stone-500">Giá mùa du lịch, lễ – tết đặt ở mục “Giá theo mùa & ngày lễ” bên dưới.</p>
              {preview?.p > 0 && <p className="mt-2 text-xs text-stone-500">Khách trả cho 1 đêm, 1 phòng: {formatVND(preview.p)} + thuế {formatVND(preview.tax)} + phí {formatVND(preview.fee)} = <b className="text-stone-800">{formatVND(preview.total)}</b> (chưa gồm phí dọn dẹp và phí dịch vụ 5% của StayHub).</p>}
            </div>

            <div><label className="label">Sức chứa (khách)</label><input className="input" type="number" min="1" value={editing.max_guests} onChange={set('max_guests')} /></div>
            <div><label className="label">Diện tích (m²)</label><input className="input" type="number" min="1" value={editing.area} onChange={set('area')} /></div>
            <div><label className="label">Giường</label><input className="input" value={editing.beds} onChange={set('beds')} placeholder="VD: 2 giường đơn" /></div>
            <div><label className="label">Hướng tầm nhìn</label>
              <input className="input" list="view-presets" value={editing.view} onChange={set('view')} placeholder="VD: Nhìn ra thành phố" />
              <datalist id="view-presets">{VIEW_PRESETS.map((v) => <option key={v} value={v} />)}</datalist></div>
            <div className="sm:col-span-2"><label className="label">Mô tả loại phòng</label>
              <textarea className="input" rows={3} maxLength={2000} value={editing.description} onChange={set('description')} placeholder="VD: Phòng 2 giường đơn rộng rãi, có máy điều hòa, minibar và phòng tắm riêng với bồn tắm và vòi sen…" /></div>
            <div className="sm:col-span-2" data-testid="category-images">
              <label className="label">Ảnh của loại phòng <span className="font-normal text-stone-400">(view, giường, phòng tắm… tối đa 12 ảnh)</span></label>
              <div className="flex flex-wrap gap-2">
                {(editing.images || []).map((img) => (
                  <div key={img.id} className="group relative h-20 w-28 overflow-hidden rounded-xl bg-stone-100">
                    <img src={img.image} alt="" className="h-full w-full object-cover" />
                    <button type="button" onClick={() => removeImage(img)} aria-label="Xóa ảnh" className="absolute right-1 top-1 rounded-full bg-white/90 p-1 text-red-600 shadow"><Trash2 className="h-3.5 w-3.5" /></button>
                  </div>
                ))}
                {files.map((f, i) => (
                  <div key={i} className="relative h-20 w-28 overflow-hidden rounded-xl bg-stone-100 ring-2 ring-brand-300">
                    <img src={URL.createObjectURL(f)} alt="" className="h-full w-full object-cover" />
                    <button type="button" onClick={() => setFiles(files.filter((_, k) => k !== i))} aria-label="Bỏ ảnh" className="absolute right-1 top-1 rounded-full bg-white/90 p-1 shadow"><X className="h-3.5 w-3.5" /></button>
                  </div>
                ))}
                <label className="flex h-20 w-28 cursor-pointer flex-col items-center justify-center gap-1 rounded-xl border-2 border-dashed border-stone-300 text-xs text-stone-500 hover:border-stone-500">
                  <ImagePlus className="h-5 w-5" />Thêm ảnh
                  <input type="file" accept="image/*" multiple className="hidden" data-testid="category-image-input"
                    onChange={(e) => { setFiles([...files, ...Array.from(e.target.files)]); e.target.value = '' }} />
                </label>
              </div>
              {files.length > 0 && <p className="mt-1 text-xs text-brand-600">{files.length} ảnh mới sẽ được tải lên khi bấm Lưu.</p>}
            </div>
            <ItemPicker label="Trong phòng tắm riêng" presets={BATHROOM_PRESETS} value={editing.bathroom_items} testid="bathroom-picker"
              onChange={(v) => setEditing({ ...editing, bathroom_items: v })} />
            <ItemPicker label="Tiện nghi trong phòng" presets={AMENITY_PRESETS} value={editing.room_amenities} testid="amenity-picker"
              onChange={(v) => setEditing({ ...editing, room_amenities: v })} />
            <div><label className="label">Hút thuốc</label>
              <select className="input" value={editing.smoking_allowed ? '1' : '0'} onChange={(e) => setEditing({ ...editing, smoking_allowed: e.target.value === '1' })}>
                <option value="0">Không hút thuốc</option><option value="1">Được hút thuốc</option></select></div>
            <div className="sm:col-span-2"><label className="label">Số phòng cụ thể (cách nhau bởi dấu phẩy) *</label><input className="input" value={editing.unit_codes} onChange={set('unit_codes')} placeholder="P101, P102, P103" />
              <p className="mt-1 text-xs text-stone-500">Số lượng phòng = số mã phòng. Phòng đã có lịch sử đặt sẽ chỉ ngừng bán khi bị bỏ khỏi danh sách.</p></div>
            <label className="flex items-center gap-2 text-sm sm:col-span-2"><input type="checkbox" className="h-4 w-4 accent-brand-600" checked={editing.is_active} onChange={(e) => setEditing({ ...editing, is_active: e.target.checked })} />Đang mở bán</label>
          </div>
        )}
      </Modal>
    </div>
  )
}

