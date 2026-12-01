import { useState } from 'react'
import { ChevronLeft, ChevronRight, Grid3x3, X } from 'lucide-react'
import { tr } from '../i18n'

export default function ImageGallery({ images = [], title }) {
  const [index, setIndex] = useState(null)
  if (!images.length) return <div className="flex aspect-[2/1] items-center justify-center rounded-2xl bg-stone-100 text-stone-400">{tr('Chưa có ảnh', 'No photos yet')}</div>
  const main = images[0]
  const rest = images.slice(1, 5)
  const next = (d) => setIndex((i) => (i + d + images.length) % images.length)

  return (
    <>
      <div className="relative grid h-[280px] gap-2 overflow-hidden rounded-3xl sm:h-[460px] sm:grid-cols-4 sm:grid-rows-2">
        <button className="sm:col-span-2 sm:row-span-2" onClick={() => setIndex(0)}>
          <img src={main.image} alt={title} className="h-full w-full object-cover transition duration-300 hover:brightness-90" />
        </button>
        {rest.map((img, i) => (
          <button key={img.id} className="hidden sm:block" onClick={() => setIndex(i + 1)}>
            <img src={img.image} alt="" className="h-full w-full object-cover transition duration-300 hover:brightness-90" />
          </button>
        ))}
        <button onClick={() => setIndex(0)} className="btn-outline absolute bottom-4 right-4 rounded-xl shadow-lg">
          <Grid3x3 className="h-4 w-4" />{tr('Xem tất cả', 'Show all')} {images.length} {tr('ảnh', 'photos')}
        </button>
      </div>
      {index != null && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/90" onClick={() => setIndex(null)}>
          <button className="absolute right-4 top-4 rounded-full bg-white/10 p-2 text-white" onClick={() => setIndex(null)}><X /></button>
          <button className="absolute left-4 rounded-full bg-white/10 p-3 text-white" onClick={(e) => { e.stopPropagation(); next(-1) }}><ChevronLeft /></button>
          <img src={images[index].image} alt="" className="max-h-[85vh] max-w-[90vw] rounded-lg" onClick={(e) => e.stopPropagation()} />
          <button className="absolute right-4 rounded-full bg-white/10 p-3 text-white" onClick={(e) => { e.stopPropagation(); next(1) }}><ChevronRight /></button>
          <span className="absolute bottom-4 text-sm text-white/80">{index + 1} / {images.length}</span>
        </div>
      )}
    </>
  )
}
