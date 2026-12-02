import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import toast from 'react-hot-toast'
import { Banknote, CalendarCheck, Check, DoorOpen, X, LogOut } from 'lucide-react'
import { hostApi } from '../../api/services'
import { errorMessage } from '../../api/client'
import { Badge, EmptyState, Modal, PageLoader, Pagination, Spinner } from '../../components/ui'
import { BOOKING_STATUS, formatDate, formatVND, guestsText } from '../../utils/format'

const TABS = [['assign', 'Cần xếp phòng'], ['in_house', 'Đang ở / trả phòng'], ['confirmed', 'Chờ thanh toán'], ['paid', 'Đã thanh toán'],
  ['completed', 'Hoàn thành'], ['cancelled', 'Đã hủy'], ['', 'Tất cả']]

export default function HostBookings() {
  const [search] = useSearchParams()
  const [tab, setTab] = useState(search.get('tab') ?? 'assign')
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null)
  const [rejecting, setRejecting] = useState(null)
  const [reason, setReason] = useState('')
  const [assigning, setAssigning] = useState(null)
  const [checkingOut, setCheckingOut] = useState(null)

  const load = useCallback(() => {
    const params = tab === 'assign' ? { needs_assign: 1, page } : tab === 'in_house' ? { in_house: 1, page } : { status: tab, page }
    return hostApi.bookings(params).then(setData)
  }, [tab, page])
  useEffect(() => { load() }, [load])

  const act = async (fn, msg) => { try { await fn(); toast.success(msg); load() } catch (e) { toast.error(errorMessage(e)) } }

  return (
    <div>
      <h1 className="text-2xl font-bold">Đơn đặt phòng</h1>
      <p className="mt-1 text-sm text-stone-500">Khách đặt là có phòng ngay – bạn chỉ cần xếp phòng cụ thể cho từng đơn và xác nhận đã thu tiền với đơn trả tại chỗ.</p>
      <div className="mt-4 flex gap-2 overflow-x-auto border-b border-stone-200">
        {TABS.map(([v, l]) => <button key={v} onClick={() => { setTab(v); setPage(1) }} className={`shrink-0 border-b-2 px-3 py-2 text-sm font-medium ${tab === v ? 'border-stone-900' : 'border-transparent text-stone-500'}`}>{l}</button>)}
      </div>
      {!data ? <PageLoader /> : !data.results.length ? <div className="mt-6"><EmptyState icon={CalendarCheck} title={tab === 'assign' ? 'Tất cả đơn đã được xếp phòng' : 'Không có đơn nào'} /></div> : (
        <div className="card mt-6 overflow-x-auto">
          <table className="w-full min-w-[980px] text-sm">
            <thead className="bg-stone-50/80 text-left text-[11px] font-semibold uppercase tracking-wider text-stone-500">
              <tr><th className="p-3">Mã</th><th className="p-3">Khách</th><th className="p-3">Chỗ ở / loại phòng</th><th className="p-3">Ngày ở</th><th className="p-3">Thanh toán</th><th className="p-3">Trạng thái</th><th className="p-3">Phòng</th><th className="p-3 text-right">Thao tác</th></tr>
            </thead>
            <tbody>
              {data.results.map((b) => (
                <tr key={b.id} className="border-t border-stone-100 align-top">
                  <td className="p-3 font-medium">#{b.id}</td>
                  <td className="min-w-[150px] p-3">{b.guest.full_name}<p className="text-xs text-stone-500">{guestsText(b)}</p>{b.note && <p className="mt-1 max-w-48 text-xs italic text-stone-500">“{b.note}”</p>}</td>
                  <td className="min-w-[170px] p-3">{b.room.title}{b.category && <p className="text-xs font-medium text-stone-600">{b.rooms_count > 1 && <b className="text-brand-600">{b.rooms_count} phòng × </b>}{b.category.name}</p>}</td>
                  <td className="whitespace-nowrap p-3">{formatDate(b.check_in)} → {formatDate(b.check_out)}<p className="text-xs text-stone-500">{b.nights} đêm</p></td>
                  <td className="min-w-[130px] p-3"><b className="whitespace-nowrap">{formatVND(b.total_price)}</b><p className="text-xs text-stone-500">{b.payment_method_display}</p></td>
                  <td className="p-3"><Badge status={b.status} map={BOOKING_STATUS} /></td>
                  <td className="min-w-[140px] p-3">
                    {b.unit
                      ? <span className="inline-flex flex-wrap items-center gap-x-1.5 gap-y-0.5 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-800"><DoorOpen className="h-3.5 w-3.5" />{(b.units?.length ? b.units : [b.unit]).map((u) => <span key={u.id} className={u.returned && b.status === 'paid' ? 'whitespace-nowrap text-stone-400 line-through' : 'whitespace-nowrap'} title={u.returned ? 'Khách đã trả phòng này' : undefined}>{u.code}</span>)}</span>
                      : b.category && ['confirmed', 'paid'].includes(b.status)
                        ? <button className="btn-primary whitespace-nowrap px-3 py-1.5" onClick={() => setAssigning(b)}><DoorOpen className="h-4 w-4" />Xếp phòng</button>
                        : <span className="text-stone-400">—</span>}
                    {b.status === 'paid' && b.units?.some((u) => u.returned) && <p className="mt-1 text-xs text-stone-500">Đã trả {b.units.filter((u) => u.returned).length}/{b.units.length} phòng</p>}
                    {b.unit && ['confirmed', 'paid'].includes(b.status) && !b.units?.some((u) => u.returned) && <button className="mt-1 block text-xs text-stone-500 underline" onClick={() => setAssigning(b)}>Đổi phòng</button>}
                  </td>
                  <td className="p-3">
                    <div className="flex justify-end gap-2">
                      {b.status === 'confirmed' && b.payment_method === 'cash' && <button className="btn-outline whitespace-nowrap px-3 py-1.5" onClick={() => act(() => hostApi.collectCash(b.id), 'Đã ghi nhận thu tiền.')}><Banknote className="h-4 w-4" />Đã thu tiền</button>}
                      {b.status === 'pending' && <>
                        <button className="btn-primary px-3 py-1.5" onClick={() => act(() => hostApi.confirm(b.id), 'Đã xác nhận đơn.')}><Check className="h-4 w-4" />Xác nhận</button>
                        <button className="btn-outline px-3 py-1.5" onClick={() => { setRejecting(b); setReason('') }}><X className="h-4 w-4" />Từ chối</button>
                      </>}
                      {b.status === 'paid' && new Date(b.check_in) <= new Date() && <button className={`whitespace-nowrap px-3 py-1.5 ${new Date(b.check_out) <= new Date() ? 'btn-primary' : 'btn-outline'}`} title="Xác nhận khách đã trả phòng – phòng sẽ trống để nhận khách mới" onClick={() => {
                        if ((b.units || []).filter((u) => !u.returned).length > 1) { setCheckingOut(b); return }
                        const early = new Date(b.check_out) > new Date(new Date().toDateString())
                        const code = (b.units || []).find((u) => !u.returned)?.code || b.unit?.code || ''
                        if (!window.confirm(early ? `Khách trả phòng sớm (dự kiến ${formatDate(b.check_out)}). Xác nhận trả phòng và mở bán lại các đêm còn lại của phòng ${code}?` : `Xác nhận khách đã trả phòng ${code}? Phòng sẽ trống để nhận khách mới.`)) return
                        act(() => hostApi.checkOut(b.id), 'Đã xác nhận trả phòng – phòng đã trống.')
                      }}><LogOut className="h-4 w-4" />Khách đã trả phòng</button>}
                      {b.status === 'completed' && b.checked_out_at && <span className="whitespace-nowrap text-xs text-emerald-700">Đã trả phòng {formatDate(b.checked_out_at, 'HH:mm dd/MM')}</span>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data && <Pagination page={page} count={data.count} onChange={setPage} />}
      <CheckOutModal booking={checkingOut} onClose={() => setCheckingOut(null)} onDone={() => { setCheckingOut(null); load() }} />
      <AssignModal booking={assigning} onClose={() => setAssigning(null)} onDone={() => { setAssigning(null); load() }} />
      <Modal open={!!rejecting} onClose={() => setRejecting(null)} title={`Từ chối đơn #${rejecting?.id}`}
        footer={<><button className="btn-ghost" onClick={() => setRejecting(null)}>Đóng</button><button className="btn-danger" onClick={() => { act(() => hostApi.reject(rejecting.id, reason), 'Đã từ chối đơn.'); setRejecting(null) }}>Từ chối</button></>}>
        <textarea className="input" rows={3} placeholder="Lý do từ chối" value={reason} onChange={(e) => setReason(e.target.value)} />
      </Modal>
    </div>
  )
}

/** Chọn phòng cụ thể còn trống (không trùng lịch) để xếp cho khách. */
function AssignModal({ booking, onClose, onDone }) {
  const [units, setUnits] = useState(null)
  const [picked, setPicked] = useState([])
  const [saving, setSaving] = useState(false)
  useEffect(() => {
    setUnits(null); setPicked([])
    if (booking) hostApi.freeUnits(booking.id).then(setUnits)
  }, [booking])
  if (!booking) return null
  const need = booking.rooms_count || 1
  // chọn đúng `need` phòng; đơn 1 phòng thì bấm phòng khác là đổi lựa chọn
  const toggle = (id) => setPicked((p) => p.includes(id) ? p.filter((x) => x !== id) : need === 1 ? [id] : p.length < need ? [...p, id] : p)
  const save = async () => {
    setSaving(true)
    try { const b = await hostApi.assignUnit(booking.id, picked); toast.success(`Đã xếp phòng ${b.units.map((u) => u.code).join(', ')} – khách đã được thông báo.`); onDone() }
    catch (e) { toast.error(errorMessage(e)) } finally { setSaving(false) }
  }
  return (
    <Modal open onClose={onClose} title={`Xếp phòng cho đơn #${booking.id}`}
      footer={<><button className="btn-ghost" onClick={onClose}>Đóng</button><button className="btn-primary" disabled={picked.length !== need || saving} onClick={save}>{saving && <Spinner className="h-4 w-4 text-white" />}Xác nhận xếp phòng</button></>}>
      <div className="space-y-4 text-sm">
        <div className="rounded-xl bg-stone-50 p-3">
          <p className="font-semibold">{booking.guest.full_name} · {guestsText(booking)}</p>
          <p className="text-stone-600">{booking.category?.name} · {formatDate(booking.check_in)} → {formatDate(booking.check_out)}</p>
        </div>
        {!units ? <Spinner /> : !units.length
          ? <p className="rounded-lg bg-amber-50 p-3 text-amber-800">Không còn phòng trống thuộc loại này trong khoảng ngày của đơn.</p>
          : units.length < need ? <p className="rounded-lg bg-amber-50 p-3 text-amber-800">Đơn đặt {need} phòng nhưng chỉ còn {units.length} phòng trống để xếp.</p>
          : (
            <div>
              <p className="mb-2 font-medium">{need > 1 ? `Chọn ${need} phòng còn trống (đã chọn ${picked.length}/${need})` : 'Chọn phòng còn trống'}</p>
              <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
                {units.map((u) => (
                  <button key={u.id} type="button" onClick={() => toggle(u.id)} aria-pressed={picked.includes(u.id)}
                    className={`rounded-xl border px-3 py-3 font-semibold transition ${picked.includes(u.id) ? 'border-stone-900 bg-stone-900 text-white' : 'border-stone-200 hover:border-stone-500'}`}>
                    {u.code}{u.floor && <span className="block text-[11px] font-normal opacity-70">Tầng {u.floor}</span>}
                  </button>
                ))}
              </div>
            </div>
          )}
      </div>
    </Modal>
  )
}

/** Đơn nhiều phòng: chọn các phòng khách đã trả, hoặc trả tất cả phòng một lần. */
function CheckOutModal({ booking, onClose, onDone }) {
  const [picked, setPicked] = useState([])
  const [saving, setSaving] = useState(false)
  useEffect(() => { setPicked([]) }, [booking])
  if (!booking) return null
  const left = booking.units.filter((u) => !u.returned)
  const done = booking.units.filter((u) => u.returned)
  const early = new Date(booking.check_out) > new Date(new Date().toDateString())
  const toggle = (id) => setPicked((p) => p.includes(id) ? p.filter((x) => x !== id) : [...p, id])
  const submit = async (ids) => {
    const all = !ids || ids.length === left.length
    setSaving(true)
    try {
      const b = await hostApi.checkOut(booking.id, all ? null : ids)
      toast.success(b.status === 'completed' ? 'Khách đã trả tất cả phòng – đơn hoàn thành, phòng đã trống.'
        : `Đã xác nhận trả phòng ${left.filter((u) => ids.includes(u.id)).map((u) => u.code).join(', ')}.`)
      onDone()
    } catch (e) { toast.error(errorMessage(e)) } finally { setSaving(false) }
  }
  return (
    <Modal open onClose={onClose} title={`Khách trả phòng – đơn #${booking.id}`}
      footer={<div className="flex w-full flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <button className="btn-outline" disabled={!picked.length || saving} onClick={() => submit(picked)}>Trả {picked.length || ''} phòng đã chọn</button>
        <button className="btn-primary" disabled={saving} onClick={() => submit(null)}>{saving && <Spinner className="h-4 w-4 text-white" />}Trả tất cả phòng</button>
      </div>}>
      <div className="space-y-4 text-sm">
        <div className="rounded-xl bg-stone-50 p-3">
          <p className="font-semibold">{booking.guest.full_name} · {booking.rooms_count} phòng {booking.category?.name}</p>
          <p className="text-stone-600">{formatDate(booking.check_in)} → {formatDate(booking.check_out)}</p>
        </div>
        <div>
          <p className="mb-2 font-medium">Chọn các phòng khách đã trả</p>
          <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
            {left.map((u) => (
              <button key={u.id} type="button" data-testid="checkout-unit" onClick={() => toggle(u.id)} aria-pressed={picked.includes(u.id)}
                className={`rounded-xl border px-3 py-3 font-semibold transition ${picked.includes(u.id) ? 'border-stone-900 bg-stone-900 text-white' : 'border-stone-200 hover:border-stone-500'}`}>
                {u.code}{u.floor && <span className="block text-[11px] font-normal opacity-70">Tầng {u.floor}</span>}
              </button>
            ))}
            {done.map((u) => (
              <span key={u.id} className="rounded-xl border border-dashed border-stone-200 px-3 py-3 text-center font-semibold text-stone-400">
                <span className="line-through">{u.code}</span><span className="block text-[11px] font-normal">Đã trả</span>
              </span>
            ))}
          </div>
        </div>
        <p className="text-xs text-stone-500">
          Trả một phần: đơn vẫn ở trạng thái đang ở cho đến khi trả phòng cuối cùng; các phòng đã trả vẫn thuộc đơn đến hết ngày {formatDate(booking.check_out)} (khách đã trả tiền).
          {early && ' Trả tất cả phòng sớm: ngày trả phòng rút về hôm nay và các đêm còn lại được mở bán.'}
        </p>
      </div>
    </Modal>
  )
}
