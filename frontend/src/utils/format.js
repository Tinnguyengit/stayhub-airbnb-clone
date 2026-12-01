import { format, parseISO } from 'date-fns'
import { vi } from 'date-fns/locale'

export const formatVND = (n) =>
  n == null ? '—' : new Intl.NumberFormat('vi-VN').format(Math.round(Number(n))) + ' ₫'

export const formatCompact = (n) => {
  const v = Number(n) || 0
  if (v >= 1e9) return (v / 1e9).toFixed(1).replace('.0', '') + ' tỷ'
  if (v >= 1e6) return (v / 1e6).toFixed(1).replace('.0', '') + ' tr'
  if (v >= 1e3) return (v / 1e3).toFixed(0) + 'k'
  return String(v)
}

export const toISO = (date) => (date ? format(date, 'yyyy-MM-dd') : '')

export const formatDate = (s, pattern = 'dd/MM/yyyy') => {
  if (!s) return '—'
  const d = typeof s === 'string' ? parseISO(s) : s
  return format(d, pattern, { locale: vi })
}

export const BOOKING_STATUS = {
  pending: { label: 'Chờ xác nhận', cls: 'bg-amber-50 text-amber-700 ring-amber-200' },
  confirmed: { label: 'Đã giữ chỗ', cls: 'bg-blue-50 text-blue-700 ring-blue-200' },
  paid: { label: 'Đã thanh toán', cls: 'bg-emerald-50 text-emerald-700 ring-emerald-200' },
  completed: { label: 'Hoàn thành', cls: 'bg-gray-100 text-gray-700 ring-gray-200' },
  cancelled: { label: 'Đã hủy', cls: 'bg-red-50 text-red-700 ring-red-200' },
  rejected: { label: 'Bị từ chối', cls: 'bg-red-50 text-red-700 ring-red-200' },
}

export const ROOM_STATUS = {
  pending: { label: 'Chờ duyệt', cls: 'bg-amber-50 text-amber-700 ring-amber-200' },
  approved: { label: 'Đang hiển thị', cls: 'bg-emerald-50 text-emerald-700 ring-emerald-200' },
  rejected: { label: 'Bị từ chối', cls: 'bg-red-50 text-red-700 ring-red-200' },
  hidden: { label: 'Đã ẩn', cls: 'bg-gray-100 text-gray-600 ring-gray-200' },
}

export const ROOM_TYPES = [
  { value: 'entire', label: 'Toàn bộ căn hộ' },
  { value: 'private', label: 'Phòng riêng' },
  { value: 'shared', label: 'Phòng chung' },
]

export const PAYMENT_METHODS = {
  vnpay: { label: 'VNPay', desc: 'Thẻ ATM / Visa / QR qua cổng VNPay' },
  bank: { label: 'Chuyển khoản ngân hàng', desc: 'Quét mã VietQR bằng app ngân hàng' },
  cash: { label: 'Thanh toán khi đến nơi', desc: 'Trả tiền trực tiếp cho chủ nhà khi nhận phòng' },
}

export const guestsText = (b) => [
  `${b.adults ?? b.num_guests} người lớn`,
  b.children ? `${b.children} trẻ em` : null,
  b.has_pets ? 'có thú cưng' : null,
].filter(Boolean).join(' · ')
