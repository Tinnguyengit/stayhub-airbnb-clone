import { format, parseISO } from 'date-fns'
import { enUS, vi } from 'date-fns/locale'
import { getLang, tr } from '../i18n'

export const formatVND = (n) =>
  n == null ? '—' : new Intl.NumberFormat('vi-VN').format(Math.round(Number(n))) + ' ₫'

export const formatCompact = (n) => {
  const v = Number(n) || 0
  if (v >= 1e9) return (v / 1e9).toFixed(1).replace('.0', '') + tr(' tỷ', 'B')
  if (v >= 1e6) return (v / 1e6).toFixed(1).replace('.0', '') + tr(' tr', 'M')
  if (v >= 1e3) return (v / 1e3).toFixed(0) + 'k'
  return String(v)
}

export const toISO = (date) => (date ? format(date, 'yyyy-MM-dd') : '')

export const formatDate = (s, pattern = 'dd/MM/yyyy') => {
  if (!s) return '—'
  const d = typeof s === 'string' ? parseISO(s) : s
  return format(d, pattern, { locale: getLang() === 'en' ? enUS : vi })
}

export const BOOKING_STATUS = {
  pending: { get label() { return tr('Chờ xác nhận', 'Pending') }, cls: 'bg-amber-50 text-amber-700 ring-amber-200' },
  confirmed: { get label() { return tr('Đã giữ chỗ', 'Held') }, cls: 'bg-blue-50 text-blue-700 ring-blue-200' },
  paid: { get label() { return tr('Đã thanh toán', 'Paid') }, cls: 'bg-emerald-50 text-emerald-700 ring-emerald-200' },
  completed: { get label() { return tr('Hoàn thành', 'Completed') }, cls: 'bg-gray-100 text-gray-700 ring-gray-200' },
  cancelled: { get label() { return tr('Đã hủy', 'Cancelled') }, cls: 'bg-red-50 text-red-700 ring-red-200' },
  rejected: { get label() { return tr('Bị từ chối', 'Rejected') }, cls: 'bg-red-50 text-red-700 ring-red-200' },
}

export const ROOM_STATUS = {
  pending: { get label() { return tr('Chờ duyệt', 'Pending review') }, cls: 'bg-amber-50 text-amber-700 ring-amber-200' },
  approved: { get label() { return tr('Đang hiển thị', 'Live') }, cls: 'bg-emerald-50 text-emerald-700 ring-emerald-200' },
  rejected: { get label() { return tr('Bị từ chối', 'Rejected') }, cls: 'bg-red-50 text-red-700 ring-red-200' },
  hidden: { get label() { return tr('Đã ẩn', 'Hidden') }, cls: 'bg-gray-100 text-gray-600 ring-gray-200' },
}

export const ROOM_TYPES = [
  { value: 'entire', get label() { return tr('Toàn bộ căn hộ', 'Entire place') } },
  { value: 'private', get label() { return tr('Phòng riêng', 'Private room') } },
  { value: 'shared', get label() { return tr('Phòng chung', 'Shared room') } },
]

export const roomTypeLabel = (v) => ROOM_TYPES.find((t) => t.value === v)?.label || v

const KINDS = { single: ['Phòng đơn', 'Single'], double: ['Phòng đôi', 'Double'], twin: ['Hai giường đơn', 'Twin'],
  family: ['Gia đình', 'Family'], dorm: ['Giường tập thể', 'Dorm bed'], suite: ['Suite', 'Suite'], entire: ['Nguyên căn', 'Entire place'] }
export const kindLabel = (k, fallback) => (KINDS[k] ? tr(...KINDS[k]) : fallback || k)

export const PAYMENT_METHODS = {
  vnpay: { label: 'VNPay', get desc() { return tr('Thẻ ATM / Visa / QR qua cổng VNPay', 'ATM / Visa / QR via VNPay') } },
  bank: { get label() { return tr('Chuyển khoản ngân hàng', 'Bank transfer') }, get desc() { return tr('Quét mã VietQR bằng app ngân hàng', 'Scan the VietQR code with your banking app') } },
  cash: { get label() { return tr('Thanh toán khi đến nơi', 'Pay at property') }, get desc() { return tr('Trả tiền trực tiếp cho chủ nhà khi nhận phòng', 'Pay the host directly at check-in') } },
}

export const guestsText = (b) => [
  tr(`${b.adults ?? b.num_guests} người lớn`, `${b.adults ?? b.num_guests} adult${(b.adults ?? b.num_guests) > 1 ? 's' : ''}`),
  b.children ? tr(`${b.children} trẻ em`, `${b.children} ${b.children > 1 ? 'children' : 'child'}`) : null,
  b.has_pets ? tr('có thú cưng', 'with pets') : null,
].filter(Boolean).join(' · ')

export const roleLabel = (r) => ({ guest: tr('Khách thuê', 'Guest'), host: tr('Chủ nhà', 'Host'), admin: tr('Quản trị viên', 'Administrator') }[r] || r)
