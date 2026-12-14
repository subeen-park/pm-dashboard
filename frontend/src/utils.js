export const GROUPS = ['기획','디자인','개발(BE)','개발(FE)','Android','iOS','QA']

export const GROUP_COLORS = {
  '기획':    'gb-plan',   '디자인':  'gb-design',
  '개발(BE)':'gb-be',     '개발(FE)':'gb-fe',
  'Android': 'gb-android','iOS':     'gb-ios',
  'QA':      'gb-qa',
}

// 입력된 그룹명을 표준 그룹명으로 변환 (엑셀/시트 업로드 시 사용)
export function normalizeGroup(raw) {
  if (!raw) return ''
  const s = String(raw).trim()
  if (!s) return ''
  const lower = s.toLowerCase().replace(/[\s\-_()[\]]/g, '')
  const rules = [
    { keys: ['기획', '기획팀', 'plan', 'planning', 'pm'], out: '기획' },
    { keys: ['디자인', '디자인팀', 'design', 'ui', 'ux'], out: '디자인' },
    { keys: ['be', 'backend', '백엔드', '서버', '개발be', 'be팀', 'server'], out: '개발(BE)' },
    { keys: ['fe', 'frontend', '프론트', '프론트엔드', '개발fe', 'fe팀', 'web', '웹'], out: '개발(FE)' },
    { keys: ['android', '안드로이드', 'aos', '안드'], out: 'Android' },
    { keys: ['ios', '아이오에스', '애플'], out: 'iOS' },
    { keys: ['qa', '품질', 'qc', '검증', '테스트'], out: 'QA' },
  ]
  for (const { keys, out } of rules) {
    if (keys.some(k => lower.includes(k))) return out
  }
  return s
}

export function today() {
  return new Date().toISOString().slice(0, 10)
}
export function addDays(d, n) {
  const dt = new Date(d); dt.setDate(dt.getDate() + n)
  return dt.toISOString().slice(0, 10)
}
export function diffDays(endStr) {
  if (!endStr) return null
  return Math.round((new Date(endStr) - new Date(today())) / 86400000)
}
// 사람이 고르는 상태 (화면 상태는 여기에 날짜 기준 임박/지연이 더해짐)
export const STATUS_OPTIONS = ['대기', '진행중', '완료', '보류']

export function getStatus(task) {
  const p = parseInt(task.progress || 0)
  const label = String(task.statusLabel || '')
  if (p >= 100 || /완료/.test(label)) return 'done'
  if (/보류|홀드|hold/i.test(label)) return 'hold'
  const d = diffDays(task.endDate)
  if (d !== null && d < 0) return 'overdue'
  if (d !== null && d <= 7) return 'risk'
  if (/대기/.test(label)) return 'pending'
  if (p > 0 || /진행/.test(label)) return 'progress'
  return 'pending'
}

// 표/간트에서 고르는 값 (대기·진행중·완료·보류)
export function chosenStatus(task) {
  const label = String(task.statusLabel || '')
  if ((task.progress || 0) >= 100 || /완료/.test(label)) return '완료'
  if (/보류|홀드|hold/i.test(label)) return '보류'
  if (/대기/.test(label)) return '대기'
  if (/진행/.test(label) || (task.progress || 0) > 0) return '진행중'
  return '대기'
}

// 상태를 바꿀 때 진행률도 맞춰줌: 완료 → 100%, 완료였다가 되돌리면 대기 0% / 그 외 90%
export function statusPatch(task, label) {
  const patch = { statusLabel: label }
  const p = task.progress || 0
  if (label === '완료') patch.progress = 100
  else if (p >= 100) patch.progress = label === '대기' ? 0 : 90
  return patch
}
export const STATUS_LABEL = { done:'완료', progress:'진행중', risk:'마감 임박', overdue:'지연', pending:'대기', hold:'보류' }
export const STATUS_CLASS = { hold:'sb-pending', done:'sb-done', progress:'sb-progress', risk:'sb-risk', overdue:'sb-overdue', pending:'sb-pending' }
