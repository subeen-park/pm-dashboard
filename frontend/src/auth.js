// 로그인 상태 (앱 전체에서 공유)
import { reactive } from 'vue'
import { splitPeople } from './wbsKit.js'

const TOKEN_KEY = 'wbs-token'

export const auth = reactive({ user: null, checked: false })

export function getToken() {
  try { return localStorage.getItem(TOKEN_KEY) || '' } catch (e) { return '' }
}
export function setSession(token, user) {
  try { token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY) } catch (e) { /* 저장 불가 환경 */ }
  auth.user = user || null
}
export function clearSession() { setSession('', null) }

// 관리자·PM: 남이 등록한 것도 지울 수 있음 (팀원 관리 등)
export function canEdit() { return !!auth.user && (auth.user.role === 'admin' || auth.user.role === 'pm') }
export function isAdmin() { return !!auth.user && auth.user.role === 'admin' }
export function isMine(task) { return !!auth.user && splitPeople(task && task.assignee).includes(auth.user.name) }
// 추가·수정은 로그인한 누구나
export function canEditTask() { return !!auth.user }
// 진행률·상태(완료 포함): 업무를 추가한 사람만 (관리자·PM은 전부)
export function canChangeStatus(task) { return canEdit() || (!!auth.user && !!task && !!task.createdBy && task.createdBy === auth.user.id) }
export const PROGRESS_LOCK_MSG = '진행률은 업무를 추가한 사람이나 관리자·PM만 바꿀 수 있어요'
// 삭제: 내가 등록한 것만 (관리자·PM은 전부)
export function canDelete(item) { return canEdit() || (!!auth.user && !!item && item.createdBy === auth.user.id) }
