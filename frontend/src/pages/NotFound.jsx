import { Link } from 'react-router-dom'
import { tr } from '../i18n'
export default function NotFound() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center text-center">
      <p className="text-6xl font-extrabold text-brand-600">404</p>
      <p className="mt-2 text-stone-600">{tr('Trang bạn tìm không tồn tại.', 'The page you\'re looking for doesn\'t exist.')}</p>
      <Link to="/" className="btn-primary mt-6">{tr('Về trang chủ', 'Back to home')}</Link>
    </div>
  )
}
