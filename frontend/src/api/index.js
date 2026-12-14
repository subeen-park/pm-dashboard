import { getToken, clearSession } from '../auth.js'

const BASE = import.meta.env.VITE_API_URL || 'http://localhost:5000/api'

function authHeaders(extra = {}) {
  const t = getToken()
  return t ? { ...extra, Authorization: 'Bearer ' + t } : extra
}

// 로그인 만료 등 401 → 로그인 화면으로
async function handle(res, label) {
  let data = null
  try { data = await res.json() } catch (e) { /* 본문 없음 */ }
  if (res.status === 401 && data && data.code === 'auth') {
    clearSession()
    window.dispatchEvent(new CustomEvent('wbs-auth-expired', { detail: data.error }))
  }
  if (!res.ok) {
    const err = new Error((data && data.error) || `${label} → ${res.status}`)
    err.status = res.status
    throw err
  }
  return data
}

// 앱 시작 시 Render 서버 워밍업
fetch(BASE.replace('/api', '/api/health')).catch(() => {})

async function http(method, path, body) {
  const opts = { method, headers: authHeaders({ 'Content-Type': 'application/json' }) }
  if (body) opts.body = JSON.stringify(body)
  const res = await fetch(BASE + path, opts)
  return handle(res, `${method} ${path}`)
}

export const api = {
  // 로그인
  signup:         (body)        => http('POST',   '/auth/signup', body),
  login:          (body)        => http('POST',   '/auth/login', body),
  me:             ()            => http('GET',    '/auth/me'),
  changePassword: (body)        => http('PUT',    '/auth/password', body),
  getUsers:       ()            => http('GET',    '/users'),
  updateUser:     (id, body)    => http('PUT',    `/users/${id}`, body),
  deleteUser:     (id)          => http('DELETE', `/users/${id}`),
  getTeams:       ()            => http('GET',    '/teams'),
  createTeam:     (name)        => http('POST',   '/teams', { name }),
  renameTeam:     (id, name)    => http('PUT',    `/teams/${id}`, { name }),
  deleteTeam:     (id)          => http('DELETE', `/teams/${id}`),

  getProjects:    ()            => http('GET',    '/projects'),
  createProject:  (body)        => http('POST',   '/projects', body),
  updateProject:  (id, body)    => http('PUT',    `/projects/${id}`, body),
  deleteProject:  (id)          => http('DELETE', `/projects/${id}`),
  
  getTasks:       (pid)         => http('GET',    `/projects/${pid}/tasks`),
  getAllTasks:    ()            => http('GET',    '/tasks'),
  createTask:     (pid, body)   => http('POST',   `/projects/${pid}/tasks`, body),
  updateTask:     (pid, tid, b) => http('PUT',    `/projects/${pid}/tasks/${tid}`, b),
  deleteTask:     (pid, tid)    => http('DELETE', `/projects/${pid}/tasks/${tid}`),
  
  // 엑셀 에러 핸들링 고도화
  uploadExcel:    async (pid, file) => {
    const formData = new FormData()
    formData.append('file', file)
    const res = await fetch(`${BASE}/projects/${pid}/tasks/upload`, {
      method: 'POST',
      headers: authHeaders(),
      body: formData
    })
    return handle(res, '엑셀 업로드')
  },
  
  uploadSheetsUrl: (pid, csvUrl) => http('POST', `/projects/${pid}/tasks/upload-sheets`, { csv_url: csvUrl }),

  // 캘린더 / 일정
  getCalendars:   ()            => http('GET',    '/calendars'),
  createCalendar: (body)        => http('POST',   '/calendars', body),
  updateCalendar: (id, body)    => http('PUT',    `/calendars/${id}`, body),
  deleteCalendar: (id)          => http('DELETE', `/calendars/${id}`),
  getEvents:      (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString()
    return http('GET', '/events' + (qs ? '?' + qs : ''))
  },
  createEvent:    (body)        => http('POST',   '/events', body),
  updateEvent:    (id, body)    => http('PUT',    `/events/${id}`, body),
  deleteEvent:    (id)          => http('DELETE', `/events/${id}`),

  getWebhook:     ()            => http('GET',    '/webhook'),
  saveWebhook:    (body)        => http('POST',   '/webhook', body),
  testWebhook:    ()            => http('POST',   '/webhook/test'),
  getLogs:        ()            => http('GET',    '/logs'),
  notifyNow:      ()            => http('POST',   '/notify/now'),
}