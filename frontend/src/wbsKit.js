// WBS 화면 공용 헬퍼 (항목 색상, 담당자 아바타, 그룹 묶기)
import { getStatus } from './utils.js'

// 항목(그룹)별 막대 색 — 흰 글씨가 잘 보이는 진한 톤
export const GROUP_PALETTE = ['#3182f6', '#f08c00', '#12b886', '#7950f2', '#e64980', '#1098ad', '#5c7cfa', '#e8590c', '#2f9e44', '#ae3ec9']

export function groupOrder(tasks) {
  const order = []
  tasks.forEach(t => { const g = t.group || '미분류'; if (!order.includes(g)) order.push(g) })
  return order
}
export function groupColorMap(tasks) {
  const m = {}
  groupOrder(tasks).forEach((g, i) => { m[g] = GROUP_PALETTE[i % GROUP_PALETTE.length] })
  return m
}

// 담당자 문자열 → 이름 배열 ("김PM, 이수연" / "김PM/이수연")
export function splitPeople(s) {
  return String(s || '').split(/[,，/;·&\n]+/).map(x => x.trim()).filter(Boolean)
}

const AVATAR_COLORS = ['#3182f6', '#f08c00', '#12b886', '#7950f2', '#e64980', '#1098ad', '#e8590c', '#5c7cfa']
export function avatarColor(name) {
  let h = 0
  for (const ch of String(name)) h = (h * 31 + ch.charCodeAt(0)) >>> 0
  return AVATAR_COLORS[h % AVATAR_COLORS.length]
}
// 한글 이름은 뒤 두 글자(박지훈 → 지훈), 그 외는 앞 두 글자
export function initials(name) {
  const n = String(name).replace(/\s+/g, '')
  if (/^[가-힣]{3,4}$/.test(n)) return n.slice(-2)
  if (/^[가-힣]/.test(n)) return n.slice(0, n.length === 2 && /^[가-힣]{2}$/.test(n) ? 2 : 1)
  return n.slice(0, 2).toUpperCase()
}

export function groupStatus(tasks) {
  const st = tasks.map(t => getStatus(t))
  if (!st.length) return 'pending'
  if (st.includes('overdue')) return 'overdue'
  if (st.includes('risk')) return 'risk'
  if (st.every(s => s === 'done')) return 'done'
  if (st.some(s => s === 'progress' || s === 'done')) return 'progress'
  return 'pending'
}
