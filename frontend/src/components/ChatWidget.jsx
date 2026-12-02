import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Bot, MessageCircle, Moon, RotateCcw, SendHorizontal, Sparkles, Star, Sun, X } from 'lucide-react'
import api from '../api/client'
import { tr, usePrefs } from '../i18n'
import { formatVND } from '../utils/format'
import { useAuth } from '../context/AuthContext'

const KEY = 'stayhub.chat'
const load = () => { try { return JSON.parse(sessionStorage.getItem(KEY)) || null } catch { return null } }
const save = (v) => { try { sessionStorage.setItem(KEY, JSON.stringify(v)) } catch { /* bỏ qua */ } }
// Cuộc trò chuyện gắn với tài khoản đang đăng nhập (đăng xuất / đổi tài khoản thì bắt đầu lại)
const USER_KEY = 'stayhub.chat.user'

const greeting = () => ({
  role: 'bot',
  text: tr('Xin chào! Mình là trợ lý StayHub 👋 Bạn muốn đi đâu, ngày nào, mấy người và ngân sách bao nhiêu? Mình sẽ gợi ý chỗ ở phù hợp ngay.',
    'Hi! I\'m the StayHub assistant 👋 Where, when, how many guests and what budget? I\'ll suggest matching stays right away.'),
  suggestions: [tr('Đà Lạt cuối tuần này, 2 người', 'Da Lat this weekend, 2 people'), tr('Villa có hồ bơi ở Phú Quốc', 'Villa with a pool in Phu Quoc'),
    tr('Phòng cho thú cưng dưới 1 triệu', 'Pet-friendly under 1 million'), tr('Chính sách hủy phòng?', 'Cancellation policy?')],
})

/** Trợ lý AI dạng bong bóng chat ở góc phải màn hình. */
export default function ChatWidget() {
  const { lang, setLang, dark, setTheme } = usePrefs()
  const { user, loading } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const saved = load()
  const [open, setOpen] = useState(false)
  const [messages, setMessages] = useState(saved?.messages || [greeting()])
  const [slots, setSlots] = useState(saved?.state || {})
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [sheetOpen, setSheetOpen] = useState(false)   // bảng đặt phòng trên điện thoại đang mở -> ẩn bong bóng
  const listRef = useRef(null)
  const inputRef = useRef(null)
  const gen = useRef(0)                 // tăng khi xóa cuộc trò chuyện -> bỏ câu trả lời đến muộn

  const roomMatch = location.pathname.match(/^\/rooms\/(\d+)/)
  const roomId = roomMatch ? Number(roomMatch[1]) : null

  useEffect(() => {
    const fn = (e) => setSheetOpen(!!e.detail)
    window.addEventListener('stayhub:sheet', fn)
    return () => window.removeEventListener('stayhub:sheet', fn)
  }, [])
  useEffect(() => save({ messages: messages.slice(-30), state: slots }), [messages, slots])
  useEffect(() => { listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' }) }, [messages, busy, open])
  useEffect(() => { if (open) setTimeout(() => inputRef.current?.focus(), 150) }, [open])
  useEffect(() => {
    if (!open) return
    const esc = (e) => e.key === 'Escape' && setOpen(false)
    document.addEventListener('keydown', esc)
    return () => document.removeEventListener('keydown', esc)
  }, [open])
  // Lời chào đổi theo ngôn ngữ khi cuộc trò chuyện còn trống
  useEffect(() => {
    setMessages((m) => (m.length === 1 && m[0].role === 'bot' && !m[0].rooms ? [greeting()] : m))
  }, [lang])

  const send = async (msg) => {
    const q = (msg ?? text).trim()
    if (!q || busy) return
    setText('')
    const history = messages.slice(-6).map((m) => ({ role: m.role === 'user' ? 'user' : 'model', text: m.text }))
    setMessages((m) => [...m, { role: 'user', text: q }])
    setBusy(true)
    const my = gen.current
    try {
      const { data } = await api.post('/assistant/chat/', { message: q, lang, state: slots, history, room_id: roomId })
      if (my !== gen.current) return
      setSlots(data.state || {})
      setMessages((m) => [...m, { role: 'bot', text: data.reply, rooms: data.rooms, total: data.total,
        searchUrl: data.search_url, seeAll: data.see_all, suggestions: data.suggestions, engine: data.engine }])
    } catch (e) {
      if (my !== gen.current) return
      const status = e.response?.status
      setMessages((m) => [...m, { role: 'bot', error: true, text: status === 429
        ? tr('Bạn nhắn hơi nhanh, đợi vài giây rồi thử lại nhé.', 'You\'re sending messages too fast – please wait a few seconds.')
        : tr('Xin lỗi, mình đang gặp sự cố kết nối. Bạn thử lại sau nhé.', 'Sorry, I\'m having trouble connecting. Please try again.') }])
    } finally { if (my === gen.current) setBusy(false) }
  }

  const reset = () => { gen.current++; setBusy(false); setSlots({}); setMessages([greeting()]) }

  // Đăng xuất hoặc đổi sang tài khoản khác -> xóa cuộc trò chuyện, đóng khung chat
  useEffect(() => {
    if (loading) return
    const uid = user ? String(user.id) : ''
    let prev = null
    try { prev = sessionStorage.getItem(USER_KEY) } catch { /* bỏ qua */ }
    if (prev && prev !== uid) {          // khách vãng lai vừa đăng nhập thì giữ nguyên cuộc trò chuyện
      reset(); setText(''); setOpen(false)
      try { sessionStorage.removeItem(KEY) } catch { /* bỏ qua */ }
    }
    try { sessionStorage.setItem(USER_KEY, uid) } catch { /* bỏ qua */ }
  }, [user, loading])
  // Trên điện thoại, trang chi tiết có thanh đặt phòng dính đáy -> đẩy bong bóng lên trên
  const lift = roomId ? 'bottom-24 lg:bottom-6' : 'bottom-5 sm:bottom-6'

  return (
    <>
      {!open && !sheetOpen && (
        <button type="button" onClick={() => setOpen(true)} aria-label={tr('Mở trợ lý AI', 'Open AI assistant')}
          className={`group fixed right-4 z-[80] flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-brand-500 to-pink-600 text-white shadow-[0_10px_30px_-6px_rgb(225_29_72_/_.6)] transition hover:scale-105 sm:right-6 ${lift}`}>
          <MessageCircle className="h-6 w-6" />
          <span className="absolute -right-0.5 -top-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-white text-brand-600 ring-2 ring-brand-500"><Sparkles className="h-2.5 w-2.5" /></span>
          <span className="pointer-events-none absolute right-16 hidden whitespace-nowrap rounded-full bg-stone-900 px-3 py-1.5 text-xs font-semibold text-white opacity-0 shadow transition group-hover:opacity-100 sm:block">
            {tr('Cần tư vấn? Hỏi trợ lý AI', 'Need help? Ask the AI assistant')}
          </span>
        </button>
      )}

      {open && (
        <section role="dialog" aria-label={tr('Trợ lý AI StayHub', 'StayHub AI assistant')}
          className={`fixed inset-x-3 z-[80] flex h-[min(620px,78dvh)] flex-col overflow-hidden rounded-3xl border border-stone-200 bg-white shadow-[0_24px_60px_-12px_rgb(0_0_0_/_.35)] animate-fade-up sm:inset-x-auto sm:right-6 sm:w-[390px] ${lift}`}>
          <header className="flex items-center gap-3 bg-gradient-to-r from-brand-600 to-pink-600 px-4 py-3 text-white">
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-white/20"><Bot className="h-5 w-5" /></span>
            <div className="min-w-0 flex-1">
              <p className="truncate font-bold leading-tight">{tr('Trợ lý StayHub', 'StayHub Assistant')}</p>
              <p className="flex items-center gap-1 text-xs text-white/80"><span className="h-1.5 w-1.5 rounded-full bg-emerald-300" />{tr('Tư vấn đặt phòng 24/7', 'Booking help 24/7')}</p>
            </div>
            <button type="button" onClick={() => setLang(lang === 'vi' ? 'en' : 'vi')} title={tr('Đổi ngôn ngữ', 'Change language')}
              className="rounded-full bg-white/15 px-2 py-1 text-xs font-bold hover:bg-white/25">{lang === 'vi' ? 'VI' : 'EN'}</button>
            <button type="button" onClick={() => setTheme(dark ? 'light' : 'dark')} aria-label={tr('Đổi nền sáng / tối', 'Toggle light / dark')}
              className="rounded-full p-1.5 hover:bg-white/15">{dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}</button>
            <button type="button" onClick={reset} aria-label={tr('Cuộc trò chuyện mới', 'New conversation')} title={tr('Cuộc trò chuyện mới', 'New conversation')}
              className="rounded-full p-1.5 hover:bg-white/15"><RotateCcw className="h-4 w-4" /></button>
            <button type="button" onClick={() => setOpen(false)} aria-label={tr('Thu nhỏ', 'Minimise')} className="rounded-full p-1.5 hover:bg-white/15"><X className="h-5 w-5" /></button>
          </header>

          <div ref={listRef} className="flex-1 space-y-3 overflow-y-auto bg-stone-50 px-3 py-4" aria-live="polite">
            {messages.map((m, i) => (
              <div key={i} className={m.role === 'user' ? 'flex justify-end' : 'flex justify-start'}>
                <div className={`max-w-[88%] ${m.role === 'user' ? '' : 'w-full'}`}>
                  <div className={`whitespace-pre-line rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${m.role === 'user'
                    ? 'rounded-br-md bg-gradient-to-r from-brand-600 to-pink-600 text-white'
                    : m.error ? 'rounded-bl-md bg-red-50 text-red-700' : 'rounded-bl-md border border-stone-200 bg-white text-stone-800'}`}>
                    {m.text}
                  </div>
                  {m.rooms?.length > 0 && (
                    <div className="mt-2 space-y-2">
                      {m.rooms.map((r) => (
                        <Link key={r.id} to={r.url} onClick={() => window.innerWidth < 640 && setOpen(false)}
                          className="flex gap-3 rounded-2xl border border-stone-200 bg-white p-2 transition hover:border-stone-400 hover:shadow-sm">
                          {r.image ? <img src={r.image} alt="" className="h-16 w-20 shrink-0 rounded-xl object-cover" /> : <span className="h-16 w-20 shrink-0 rounded-xl bg-stone-100" />}
                          <span className="min-w-0 flex-1">
                            <span className="line-clamp-1 text-sm font-semibold text-stone-900">{r.title}</span>
                            <span className="block truncate text-xs text-stone-500">{r.city}{r.category ? ` · ${r.category}` : ''}</span>
                            <span className="mt-0.5 flex items-center gap-2 text-xs">
                              <b className="text-stone-900">{formatVND(r.price)}</b><span className="text-stone-500">{tr('/đêm', '/night')}</span>
                              {r.rating && <span className="flex items-center gap-0.5 text-stone-600"><Star className="h-3 w-3 fill-amber-400 text-amber-400" />{r.rating.toFixed(1)}</span>}
                            </span>
                          </span>
                        </Link>
                      ))}
                      {m.total > m.rooms.length && m.searchUrl && (
                        <button type="button" onClick={() => { navigate(m.searchUrl); if (window.innerWidth < 640) setOpen(false) }}
                          className="w-full rounded-xl border border-dashed border-stone-300 py-2 text-xs font-semibold text-stone-700 hover:border-stone-900">
                          {m.seeAll} ({m.total})
                        </button>
                      )}
                    </div>
                  )}
                  {m.role === 'bot' && i === messages.length - 1 && m.suggestions?.length > 0 && !busy && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {m.suggestions.map((s) => (
                        <button key={s} type="button" onClick={() => send(s)}
                          className="rounded-full border border-brand-200 bg-white px-3 py-1 text-xs font-medium text-brand-700 transition hover:bg-brand-50">{s}</button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {busy && (
              <div className="flex justify-start" aria-label={tr('Trợ lý đang trả lời', 'Assistant is typing')}>
                <div className="flex gap-1 rounded-2xl rounded-bl-md border border-stone-200 bg-white px-4 py-3">
                  {[0, 1, 2].map((k) => <span key={k} className="h-2 w-2 animate-bounce rounded-full bg-stone-400" style={{ animationDelay: `${k * 120}ms` }} />)}
                </div>
              </div>
            )}
          </div>

          <form onSubmit={(e) => { e.preventDefault(); send() }} className="flex items-end gap-2 border-t border-stone-200 bg-white p-3">
            <textarea ref={inputRef} rows={1} value={text} maxLength={500}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }}
              placeholder={roomId ? tr('Hỏi về chỗ ở này...', 'Ask about this stay...') : tr('VD: Nha Trang 24–26/12, 4 người', 'e.g. Nha Trang Dec 24–26, 4 people')}
              className={`no-scrollbar max-h-28 min-h-[42px] flex-1 resize-none rounded-2xl border border-stone-300 bg-white px-3.5 py-2.5 text-sm outline-none placeholder:truncate placeholder:text-xs placeholder:leading-5 focus:border-stone-900 ${text ? 'overflow-y-auto' : 'overflow-hidden whitespace-nowrap'}`} />
            <button type="submit" disabled={!text.trim() || busy} aria-label={tr('Gửi', 'Send')}
              className="flex h-[42px] w-[42px] shrink-0 items-center justify-center rounded-full bg-gradient-to-r from-brand-600 to-pink-600 text-white transition disabled:opacity-40">
              <SendHorizontal className="h-5 w-5" />
            </button>
          </form>
        </section>
      )}
    </>
  )
}
