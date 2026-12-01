import { Link } from 'react-router-dom'
export default function NotFound() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center text-center">
      <p className="text-6xl font-extrabold text-brand-600">404</p>
      <p className="mt-2 text-stone-600">Trang bạn tìm không tồn tại.</p>
      <Link to="/" className="btn-primary mt-6">Về trang chủ</Link>
    </div>
  )
}
