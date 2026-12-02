/**
 * Liên kết mở Google Maps.
 *  - Máy tính: mở tab mới trên google.com/maps.
 *  - Điện thoại / máy tính bảng: mở ngay trong tab hiện tại để hệ điều hành chuyển sang ứng dụng
 *    Google Maps (liên kết google.com/maps và maps.app.goo.gl là "universal link"/"app link" –
 *    máy có cài app thì vào app, chưa cài thì mở trang web Google Maps).
 */
const isTouchDevice = () =>
  typeof window !== 'undefined' &&
  (window.matchMedia('(pointer: coarse)').matches || /Android|iPhone|iPad|iPod/i.test(navigator.userAgent))

export default function MapLink({ href, children, ...rest }) {
  const onClick = (e) => {
    if (!isTouchDevice()) return            // để trình duyệt mở tab mới (target=_blank)
    e.preventDefault()
    window.location.href = href             // cùng tab -> Android/iOS chuyển sang app Google Maps
  }
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" onClick={onClick} {...rest}>{children}</a>
  )
}
