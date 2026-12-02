import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { CalendarRange, Pencil, Plus, Sparkles, Trash2, TrendingDown, TrendingUp } from 'lucide-react'
import { hostApi } from '../api/services'
import { errorMessage } from '../api/client'
import { formatDate } from '../utils/format'
import { Modal, Spinner } from './ui'

// Gợi ý nhanh các dịp phổ biến ở Việt Nam (chủ nhà sửa lại ngày / mức % nếu cần)
function presets() {
  const y = new Date().getFullYear()
  const next = (m, d) => (new Date(y, m - 1, d) < new Date() ? y + 1 : y)
  const iso = (yy, m, d) => `${yy}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
  // Mùng 1 Tết Nguyên đán (âm lịch) các năm tới
  const TET = { 2026: [2, 17], 2027: [2, 6], 2028: [1, 26], 2029: [2, 13], 2030: [2, 3] }
  const ty = Object.keys(TET).map(Number).find((k) => new Date(k, TET[k][0] - 1, TET[k][1] + 5) >= new Date()) || 2030
  const t = new Date(ty, TET[ty][0] - 1, TET[ty][1])
  const shift = (days) => { const d = new Date(t); d.setDate(d.getDate() + days); return iso(d.getFullYear(), d.getMonth() + 1, d.getDate()) }
  const sy = next(8, 31)
  return [
    { name: `Tết Nguyên đán ${ty}`, start_date: shift(-3), end_date: shift(5), adjust_percent: 50 },
    { name: 'Tết Dương lịch', start_date: iso(next(12, 31), 12, 31), end_date: iso(next(12, 31) + 1, 1, 1), adjust_percent: 30 },
    { name: 'Lễ 30/4 – 1/5', start_date: iso(next(5, 3), 4, 30), end_date: iso(next(5, 3), 5, 3), adjust_percent: 40 },
    { name: 'Quốc khánh 2/9', start_date: iso(sy, 8, 30), end_date: iso(sy, 9, 2), adjust_percent: 30 },
    { name: 'Mùa hè cao điểm', start_date: iso(next(8, 31), 6, 1), end_date: iso(next(8, 31), 8, 31), adjust_percent: 20 },
    { name: 'Mùa thấp điểm (giảm giá)', start_date: iso(next(11, 30), 10, 1), end_date: iso(next(11, 30), 11, 30), adjust_percent: -10 },
  ]
}

const EMPTY = { name: '', start_date: '', end_date: '', adjust_percent: 20, category: '' }

/** Chủ nhà đặt giá theo mùa du lịch / ngày lễ – tết: tăng hoặc giảm % trong một khoảng ngày. */
export default function PriceRules({ roomId, categories = [] }) {
  const [rules, setRules] = useState(null)
  const [editing, setEditing] = useState(null)
  const [saving, setSaving] = useState(false)
  const load = useCallback(() => hostApi.priceRules(roomId).then(setRules), [roomId])
  useEffect(() => { load() }, [load])

  const save = async () => {
    const payload = { ...editing, room: roomId, category: editing.category || null }
    setSaving(true)
    try {
      if (editing.id) await hostApi.updatePriceRule(editing.id, payload)
      else await hostApi.createPriceRule(payload)
      toast.success('Đã lưu giá theo dịp.'); setEditing(null); load()
    } catch (e) { toast.error(errorMessage(e)) } finally { setSaving(false) }
  }
  const remove = async (r) => {
    if (!window.confirm(`Xóa “${r.name}”?`)) return
    try { await hostApi.deletePriceRule(r.id); load() } catch (e) { toast.error(errorMessage(e)) }
  }
  const today = new Date().toISOString().slice(0, 10)

  return (
    <div className="card p-6" data-testid="price-rules">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-semibold">Giá theo mùa & ngày lễ</h2>
          <p className="text-sm text-stone-500">Tăng (hoặc giảm) giá theo % trong các dịp lễ – tết, mùa du lịch. Dịp đặc biệt được ưu tiên hơn giá cuối tuần; giá theo số khách vẫn được áp trước khi tính %.</p>
        </div>
        <button type="button" className="btn-outline" onClick={() => setEditing({ ...EMPTY })}><Plus className="h-4 w-4" />Thêm dịp</button>
      </div>
      <div className="mb-4 flex flex-wrap gap-2">
        <span className="flex items-center gap-1 text-xs font-medium text-stone-500"><Sparkles className="h-3.5 w-3.5" />Gợi ý nhanh:</span>
        {presets().map((p) => (
          <button key={p.name} type="button" className="rounded-full border border-stone-200 px-3 py-1 text-xs hover:border-stone-500" onClick={() => setEditing({ ...EMPTY, ...p })}>
            {p.name} ({p.adjust_percent > 0 ? '+' : ''}{p.adjust_percent}%)</button>
        ))}
      </div>
      {!rules ? <Spinner /> : !rules.length ? <p className="rounded-xl bg-stone-50 p-4 text-sm text-stone-500">Chưa có dịp nào – giá luôn theo giá chuẩn (và giá cuối tuần nếu có).</p> : (
        <div className="space-y-2">
          {rules.map((r) => {
            const up = Number(r.adjust_percent) >= 0
            const past = r.end_date < today
            return (
              <div key={r.id} className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-stone-200 p-3 ${past ? 'opacity-50' : ''}`}>
                <div className="flex min-w-0 items-center gap-3">
                  <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full ${up ? 'bg-amber-50 text-amber-700' : 'bg-emerald-50 text-emerald-700'}`}>{up ? <TrendingUp className="h-4 w-4" /> : <TrendingDown className="h-4 w-4" />}</span>
                  <div className="min-w-0">
                    <p className="font-semibold">{r.name} <span className={up ? 'text-amber-700' : 'text-emerald-700'}>{up ? '+' : ''}{Number(r.adjust_percent)}%</span>{past && <span className="ml-2 text-xs font-normal">Đã qua</span>}</p>
                    <p className="flex items-center gap-1 text-xs text-stone-500"><CalendarRange className="h-3.5 w-3.5" />{formatDate(r.start_date)} → {formatDate(r.end_date)} · {r.category_name || 'Mọi loại phòng'}</p>
                  </div>
                </div>
                <div className="flex gap-1">
                  <button type="button" className="rounded-full p-2 hover:bg-stone-100" aria-label="Sửa" onClick={() => setEditing({ ...r, category: r.category || '' })}><Pencil className="h-4 w-4" /></button>
                  <button type="button" className="rounded-full p-2 text-red-600 hover:bg-red-50" aria-label="Xóa" onClick={() => remove(r)}><Trash2 className="h-4 w-4" /></button>
                </div>
              </div>
            )
          })}
        </div>
      )}
      <Modal open={!!editing} onClose={() => setEditing(null)} title={editing?.id ? 'Sửa giá theo dịp' : 'Thêm giá theo dịp'}
        footer={<><button type="button" className="btn-ghost" onClick={() => setEditing(null)}>Hủy</button><button type="button" className="btn-primary" disabled={saving || !editing?.name || !editing?.start_date || !editing?.end_date} onClick={save}>{saving && <Spinner className="h-4 w-4 text-white" />}Lưu</button></>}>
        {editing && (
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2"><label className="label">Tên dịp *</label><input className="input" value={editing.name} onChange={(e) => setEditing({ ...editing, name: e.target.value })} placeholder="VD: Tết Nguyên đán, Mùa hè" /></div>
            <div><label className="label">Từ ngày *</label><input className="input" type="date" value={editing.start_date} onChange={(e) => setEditing({ ...editing, start_date: e.target.value })} /></div>
            <div><label className="label">Đến ngày (đêm cuối) *</label><input className="input" type="date" value={editing.end_date} onChange={(e) => setEditing({ ...editing, end_date: e.target.value })} /></div>
            <div><label className="label">Điều chỉnh giá (%)</label><input className="input" type="number" min="-90" max="500" step="1" value={editing.adjust_percent} onChange={(e) => setEditing({ ...editing, adjust_percent: e.target.value })} />
              <p className="mt-1 text-xs text-stone-500">Số dương = tăng giá, số âm = giảm giá.</p></div>
            <div><label className="label">Áp dụng cho</label>
              <select className="input" value={editing.category || ''} onChange={(e) => setEditing({ ...editing, category: e.target.value })}>
                <option value="">Mọi loại phòng</option>
                {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select></div>
          </div>
        )}
      </Modal>
    </div>
  )
}
