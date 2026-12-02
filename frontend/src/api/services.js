import api from './client'

const d = (p) => p.then((r) => r.data)

export const authApi = {
  login: (email, password, role) => d(api.post('/auth/login/', { email, password, ...(role ? { role } : {}) })),
  checkAvailability: (payload) => d(api.post('/auth/check-availability/', payload)),
  register: (payload) => d(api.post('/auth/register/', payload)),
  logout: (refresh) => api.post('/auth/logout/', { refresh }),
  me: () => d(api.get('/auth/me/')),
  updateMe: (payload) => d(api.patch('/auth/me/', payload)),
  changePassword: (payload) => d(api.post('/auth/change-password/', payload)),
  deleteAccount: (password) => d(api.post('/auth/delete-account/', { password })),
  resetRequest: (email, role) => d(api.post('/auth/password-reset/', { email, ...(role ? { role } : {}) })),
  resetConfirm: (payload) => d(api.post('/auth/password-reset/confirm/', payload)),
}

export const roomApi = {
  list: (params) => d(api.get('/rooms/', { params })),
  get: (id) => d(api.get(`/rooms/${id}/`)),
  cities: () => d(api.get('/rooms/cities/')),
  stats: () => d(api.get('/rooms/stats/')),
  unavailable: (id) => d(api.get(`/rooms/${id}/unavailable-dates/`)),
  quote: (id, check_in, check_out, category_id) => d(api.get(`/rooms/${id}/quote/`, { params: { check_in, check_out, category_id } })),
  availability: (id, check_in, check_out, rooms, guests) => d(api.get(`/rooms/${id}/availability/`, { params: { check_in, check_out, rooms, guests } })),
  amenities: () => d(api.get('/amenities/')),
}

export const bookingApi = {
  create: (payload) => d(api.post('/bookings/', payload)),
  mine: (params) => d(api.get('/bookings/', { params })),
  cancel: (id, reason) => d(api.post(`/bookings/${id}/cancel/`, { reason })),
}

export const paymentApi = {
  create: (booking_id, bank_code) => d(api.post('/payments/vnpay/create/', { booking_id, bank_code })),
  verifyReturn: (search) => d(api.get(`/payments/vnpay/return/${search}`)),
  banks: () => d(api.get('/payments/banks/')),
  methods: () => d(api.get('/payments/methods/')),
  bankQR: (booking_id) => d(api.get('/payments/bank/qr/', { params: { booking_id } })),
  bankComplete: (booking_id) => d(api.post('/payments/bank/complete/', { booking_id })),
}

export const reviewApi = {
  forRoom: (room, page = 1) => d(api.get('/reviews/', { params: { room, page } })),
  create: (payload) => d(api.post('/reviews/', payload)),
  reply: (id, reply) => d(api.post(`/reviews/${id}/reply/`, { reply })),
  forHost: (params) => d(api.get('/reviews/mine-as-host/', { params })),
}

export const hostApi = {
  rooms: (params) => d(api.get('/host/rooms/', { params })),
  room: (id) => d(api.get(`/host/rooms/${id}/`)),
  createRoom: (formData) => d(api.post('/host/rooms/', formData)),
  updateRoom: (id, formData) => d(api.patch(`/host/rooms/${id}/`, formData)),
  deleteRoom: (id) => api.delete(`/host/rooms/${id}/`),
  uploadImages: (id, formData) => d(api.post(`/host/rooms/${id}/images/`, formData)),
  deleteImage: (id, imageId) => api.delete(`/host/rooms/${id}/images/${imageId}/`),
  setCover: (id, imageId) => d(api.post(`/host/rooms/${id}/images/${imageId}/set-cover/`)),
  toggleVisibility: (id) => d(api.post(`/host/rooms/${id}/toggle-visibility/`)),
  blockedDates: (id) => d(api.get(`/host/rooms/${id}/blocked-dates/`)),
  addBlockedDate: (id, payload) => d(api.post(`/host/rooms/${id}/blocked-dates/`, payload)),
  deleteBlockedDate: (id, blockId) => api.delete(`/host/rooms/${id}/blocked-dates/${blockId}/`),
  bookings: (params) => d(api.get('/host/bookings/', { params })),
  confirm: (id) => d(api.post(`/host/bookings/${id}/confirm/`)),
  reject: (id, reason) => d(api.post(`/host/bookings/${id}/reject/`, { reason })),
  complete: (id) => d(api.post(`/host/bookings/${id}/complete/`)),
  checkOut: (id, unitIds) => d(api.post(`/host/bookings/${id}/check-out/`, unitIds?.length ? { unit_ids: unitIds } : {})),
  freeUnits: (id) => d(api.get(`/host/bookings/${id}/free-units/`)),
  assignUnit: (id, ids) => d(api.post(`/host/bookings/${id}/assign-unit/`, { unit_ids: Array.isArray(ids) ? ids : [ids] })),
  collectCash: (id) => d(api.post(`/host/bookings/${id}/collect-cash/`)),
  categories: (room) => d(api.get('/host/categories/', { params: { room } })),
  createCategory: (payload) => d(api.post('/host/categories/', payload)),
  updateCategory: (id, payload) => d(api.patch(`/host/categories/${id}/`, payload)),
  deleteCategory: (id) => api.delete(`/host/categories/${id}/`),
  priceRules: (roomId) => d(api.get('/host/price-rules/', { params: { room: roomId } })),
  createPriceRule: (payload) => d(api.post('/host/price-rules/', payload)),
  updatePriceRule: (id, payload) => d(api.patch(`/host/price-rules/${id}/`, payload)),
  deletePriceRule: (id) => api.delete(`/host/price-rules/${id}/`),
  uploadCategoryImages: (id, files) => { const fd = new FormData(); files.forEach((f) => fd.append('images', f)); return d(api.post(`/host/categories/${id}/images/`, fd)) },
  deleteCategoryImage: (id, imageId) => api.delete(`/host/categories/${id}/images/${imageId}/`),
  payout: () => d(api.get('/host/payout/')),
  savePayout: (payload) => d(api.put('/host/payout/', payload)),
}

export const notificationApi = {
  list: (params) => d(api.get('/notifications/', { params })),
  unread: () => d(api.get('/notifications/unread-count/')),
  read: (id) => d(api.post(`/notifications/${id}/read/`)),
  readAll: () => d(api.post('/notifications/read-all/')),
}

export const reportApi = {
  monthly: (params) => d(api.get('/reports/revenue/monthly/', { params })),
  byRoom: (params) => d(api.get('/reports/revenue/by-room/', { params })),
  summary: (params) => d(api.get('/reports/summary/', { params })),
  exportCsv: (params) => api.get('/reports/revenue/by-room/', { params: { ...params, export: 'csv' }, responseType: 'blob' }),
}

export const adminApi = {
  rooms: (params) => d(api.get('/admin/rooms/', { params })),
  room: (id) => d(api.get(`/admin/rooms/${id}/`)),
  approve: (id) => d(api.post(`/admin/rooms/${id}/approve/`)),
  reject: (id, reason) => d(api.post(`/admin/rooms/${id}/reject/`, { reason })),
  users: (params) => d(api.get('/admin/users/', { params })),
  updateUser: (id, payload) => d(api.patch(`/admin/users/${id}/`, payload)),
  reviews: (params) => d(api.get('/admin/reviews/', { params })),
  toggleReview: (id) => d(api.post(`/admin/reviews/${id}/toggle-visibility/`)),
  deleteReview: (id) => api.delete(`/admin/reviews/${id}/`),
}
