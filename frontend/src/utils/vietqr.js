// Sinh chuỗi VietQR (chuẩn EMVCo/NAPAS) phía trình duyệt – dùng để xem trước mã QR tài khoản.
const tlv = (tag, value) => `${tag}${String(value.length).padStart(2, '0')}${value}`

export function crc16(data) {
  let crc = 0xffff
  for (const byte of new TextEncoder().encode(data)) {
    crc ^= byte << 8
    for (let i = 0; i < 8; i++) crc = (crc & 0x8000 ? (crc << 1) ^ 0x1021 : crc << 1) & 0xffff
  }
  return crc.toString(16).toUpperCase().padStart(4, '0')
}

export function buildPayload(bin, accountNo, amount, content) {
  const merchant = tlv('00', 'A000000727') + tlv('01', tlv('00', bin) + tlv('01', accountNo)) + tlv('02', 'QRIBFTTA')
  let data = tlv('00', '01') + tlv('01', amount ? '12' : '11') + tlv('38', merchant) + tlv('53', '704')
  if (amount) data += tlv('54', String(Math.round(amount)))
  data += tlv('58', 'VN')
  if (content) data += tlv('62', tlv('08', content))
  data += '6304'
  return data + crc16(data)
}
