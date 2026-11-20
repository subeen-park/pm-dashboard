<template>
  <div v-if="modelValue" class="ua-overlay" @click.self="close">
    <div class="ua-modal" role="dialog" aria-label="팀원 관리">
      <div class="ua-head">
        <div>
          <div class="ua-title">팀원 관리</div>
          <div class="ua-sub">누구나 프로젝트·업무를 추가하고 수정할 수 있어요. 삭제는 등록한 사람만 할 수 있고, 관리자·PM은 모두 지울 수 있어요.</div>
        </div>
        <button class="ua-close" @click="close" aria-label="닫기">✕</button>
      </div>

      <!-- 팀 필터 -->
      <div class="team-bar">
        <button class="tf" :class="{ on: teamFilter === '' }" @click="teamFilter = ''">전체 <b>{{ users.length }}</b></button>
        <button v-for="t in teams" :key="t.id" class="tf" :class="{ on: teamFilter === t.id }" @click="teamFilter = t.id">
          {{ t.name }} <b>{{ countIn(t.id) }}</b>
        </button>
        <button v-if="countIn('') " class="tf" :class="{ on: teamFilter === 'none' }" @click="teamFilter = 'none'">팀 없음 <b>{{ countIn('') }}</b></button>
        <button v-if="admin" class="tf-manage" @click="teamEdit = !teamEdit">{{ teamEdit ? '팀 편집 닫기' : '팀 이름 바꾸기 · 추가' }}</button>
      </div>

      <!-- 팀 편집 (관리자) -->
      <div v-if="teamEdit && admin" class="team-edit">
        <div v-for="t in teams" :key="t.id" class="te-row">
          <input v-model.trim="t.draft" @keydown.enter="renameTeam(t)" />
          <button class="edit" :disabled="!t.draft || t.draft === t.name" @click="renameTeam(t)">이름 저장</button>
          <button class="del" @click="removeTeam(t)">삭제</button>
        </div>
        <div class="te-row">
          <input v-model.trim="newTeam" placeholder="새 팀 이름" @keydown.enter="addTeam" />
          <button class="edit" :disabled="!newTeam" @click="addTeam">추가</button>
        </div>
      </div>

      <div v-if="loading" class="ua-state">불러오는 중...</div>
      <table v-else class="ua-table">
        <thead><tr><th>이름</th><th>팀</th><th>아이디</th><th>가입일</th><th>권한</th><th></th></tr></thead>
        <tbody>
          <tr v-if="!shownUsers.length"><td colspan="6" class="ua-empty">이 팀에는 아직 아무도 없어요</td></tr>
          <tr v-for="u in shownUsers" :key="u.id">
            <td><avatar-stack :value="u.name" :size="24" show-name /><span v-if="u.id === meId" class="me-tag">나</span></td>
            <td>{{ teamName(u.teamId) }}</td>
            <td class="mono">{{ u.loginId }}</td>
            <td class="mono muted">{{ (u.createdAt || '').slice(0, 10) }}</td>
            <td>
              <select :value="u.role" :disabled="!admin || savingId === u.id" @change="changeRole(u, $event.target.value)">
                <option value="admin">관리자</option>
                <option value="pm">PM</option>
                <option value="member">팀원</option>
              </select>
            </td>
            <td class="c acts">
              <button v-if="admin" class="edit" @click="openEdit(u)">수정</button>
              <button v-if="admin && u.id !== meId" class="del" @click="askDelete(u)">탈퇴</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 팀원 정보 수정 -->
    <div v-if="edit.open" class="ua-overlay top" @click.self="edit.open = false">
      <form class="ed-modal" @submit.prevent="saveEdit">
        <div class="ua-title">팀원 정보 수정</div>
        <label>이름 <small>바꾸면 WBS 업무 담당자 이름도 같이 바뀌어요</small>
          <input v-model.trim="edit.name" />
        </label>
        <label>아이디
          <input v-model.trim="edit.loginId" autocomplete="off" />
        </label>
        <label>새 비밀번호 <small>비워두면 그대로예요. 잊어버린 팀원에게 임시 비밀번호를 줄 때 써요</small>
          <input v-model="edit.password" type="text" autocomplete="off" placeholder="6자 이상" />
        </label>
        <label>팀
          <select v-model="edit.teamId">
            <option value="">팀 없음</option>
            <option v-for="t in teams" :key="t.id" :value="t.id">{{ t.name }}</option>
          </select>
        </label>
        <label>권한
          <select v-model="edit.role" :disabled="edit.id === meId && edit.role === 'admin' && adminCount <= 1">
            <option value="admin">관리자</option>
            <option value="pm">PM</option>
            <option value="member">팀원</option>
          </select>
        </label>
        <div v-if="edit.error" class="ed-err">{{ edit.error }}</div>
        <div class="ed-actions">
          <button type="button" class="ed-cancel" @click="edit.open = false">취소</button>
          <button type="submit" class="ed-save" :disabled="edit.busy">{{ edit.busy ? '저장 중...' : '저장' }}</button>
        </div>
      </form>
    </div>

    <confirm-modal :open="confirm.open" title="팀원 탈퇴" :description="confirm.desc" confirm-text="탈퇴" variant="danger"
      :loading="confirm.loading" @confirm="doDelete" @cancel="confirm.open = false" />
  </div>
</template>

<script>
import { api } from '../api/index.js'
import { auth, isAdmin } from '../auth.js'
import AvatarStack from './AvatarStack.vue'
import ConfirmModal from './ConfirmModal.vue'

export default {
  name: 'UserAdmin',
  components: { AvatarStack, ConfirmModal },
  props: { modelValue: Boolean },
  emits: ['update:modelValue', 'toast'],
  data() { return { users: [], loading: false, savingId: '', confirm: { open: false, desc: '', loading: false, user: null },
    edit: { open: false, id: '', name: '', loginId: '', password: '', role: 'member', teamId: '', error: '', busy: false },
    teams: [], teamFilter: '', teamEdit: false, newTeam: '' } },
  computed: {
    admin() { return isAdmin() },
    meId() { return auth.user && auth.user.id },
    shownUsers() {
      if (!this.teamFilter) return this.users
      if (this.teamFilter === 'none') return this.users.filter(u => !this.teams.some(t => t.id === u.teamId))
      return this.users.filter(u => u.teamId === this.teamFilter)
    },
    adminCount() { return this.users.filter(u => u.role === 'admin').length },
  },
  watch: { modelValue(v) { if (v) this.load() } },
  methods: {
    close() { this.$emit('update:modelValue', false) },
    teamName(id) { const t = this.teams.find(x => x.id === id); return t ? t.name : '-' },
    countIn(id) { return id ? this.users.filter(u => u.teamId === id).length : this.users.filter(u => !this.teams.some(t => t.id === u.teamId)).length },
    async loadTeams() {
      try { this.teams = (await api.getTeams()).map(t => ({ ...t, draft: t.name })) } catch (e) { /* 팀 없이도 목록은 보임 */ }
    },
    async renameTeam(t) {
      if (!t.draft || t.draft === t.name) return
      try { await api.renameTeam(t.id, t.draft); t.name = t.draft; this.$emit('toast', { msg: `팀 이름을 '${t.name}'(으)로 바꿨어요`, type: 'ok' }) }
      catch (e) { this.$emit('toast', { msg: e.message, type: 'err' }) }
    },
    async addTeam() {
      if (!this.newTeam) return
      try { const t = await api.createTeam(this.newTeam); this.teams.push({ ...t, draft: t.name }); this.newTeam = '' }
      catch (e) { this.$emit('toast', { msg: e.message, type: 'err' }) }
    },
    async removeTeam(t) {
      try { await api.deleteTeam(t.id); this.teams = this.teams.filter(x => x.id !== t.id); if (this.teamFilter === t.id) this.teamFilter = '' }
      catch (e) { this.$emit('toast', { msg: e.message, type: 'err' }) }
    },
    async load() {
      this.loading = true
      this.loadTeams()
      try { this.users = await api.getUsers() } catch (e) { this.$emit('toast', { msg: e.message, type: 'err' }) }
      finally { this.loading = false }
    },
    async changeRole(u, role) {
      const before = u.role
      u.role = role
      this.savingId = u.id
      try {
        await api.updateUser(u.id, { role })
        this.$emit('toast', { msg: `${u.name} → ${{ admin: '관리자', pm: 'PM', member: '팀원' }[role]}`, type: 'ok' })
      } catch (e) {
        u.role = before
        this.$emit('toast', { msg: e.message, type: 'err' })
      } finally { this.savingId = '' }
    },
    openEdit(u) {
      this.edit = { open: true, id: u.id, name: u.name, loginId: u.loginId, password: '', role: u.role, teamId: u.teamId || '', error: '', busy: false, orig: u }
    },
    async saveEdit() {
      const e = this.edit, o = e.orig
      const body = {}
      if (e.name !== o.name) body.name = e.name
      if (e.loginId !== o.loginId) body.loginId = e.loginId
      if (e.role !== o.role) body.role = e.role
      if (e.teamId !== (o.teamId || '')) body.teamId = e.teamId
      if (e.password) {
        if (e.password.length < 6) { e.error = '비밀번호는 6자 이상이어야 해요'; return }
        body.newPassword = e.password
      }
      if (!Object.keys(body).length) { e.open = false; return }
      e.busy = true; e.error = ''
      try {
        const res = await api.updateUser(e.id, body)
        Object.assign(o, res.user)
        if (e.id === this.meId) auth.user = { ...auth.user, ...res.user }
        const extra = res.renamedTasks ? ` (업무 ${res.renamedTasks}개 담당자 이름도 바꿨어요)` : ''
        this.$emit('toast', { msg: `${res.user.name} 님 정보를 저장했어요${extra}`, type: 'ok' })
        e.open = false
      } catch (err) { e.error = err.message } finally { e.busy = false }
    },
    askDelete(u) {
      const name = String(u.name).replace(/[&<>"']/g, '')
      this.confirm = { open: true, loading: false, user: u, desc: `<b>${name}</b> 님을 탈퇴시킬까요?<br>더 이상 로그인할 수 없고, WBS 업무와 일정은 그대로 남아요.` }
    },
    async doDelete() {
      const u = this.confirm.user
      this.confirm.loading = true
      try {
        await api.deleteUser(u.id)
        this.users = this.users.filter(x => x.id !== u.id)
        this.$emit('toast', { msg: `${u.name} 님을 탈퇴시켰어요`, type: 'info' })
      } catch (e) { this.$emit('toast', { msg: e.message, type: 'err' }) }
      finally { this.confirm = { open: false, desc: '', loading: false, user: null } }
    },
  },
}
</script>

<style scoped>
.ua-overlay { position: fixed; inset: 0; background: rgba(15,23,42,.45); backdrop-filter: blur(4px); z-index: 500; display: flex; align-items: center; justify-content: center; padding: 20px }
.ua-modal { width: 720px; max-width: 100%; max-height: 85vh; overflow: auto; background: var(--bg2); border: 1px solid var(--border); border-radius: 16px; padding: 22px 24px; box-shadow: var(--shadow-lg) }
.ua-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px }
.ua-title { font-size: 18px; font-weight: 800; color: var(--text); letter-spacing: -.02em; margin-bottom: 4px }
.ua-sub { font-size: 13px; color: var(--text-sub); line-height: 1.5 }
.ua-close { border: none; background: none; font-size: 16px; color: var(--muted); cursor: pointer; padding: 4px 6px; border-radius: 6px }
.ua-close:hover { background: var(--bg3); color: var(--text) }
.ua-state { padding: 40px; text-align: center; color: var(--muted); font-size: 13.5px }
.ua-table { width: 100%; border-collapse: collapse }
.ua-table th { text-align: left; font-size: 12.5px; font-weight: 700; color: var(--text-sub); padding: 9px 10px; background: var(--bg3); border-bottom: 1px solid var(--border2) }
.ua-table td { padding: 10px; font-size: 14px; color: var(--text); border-bottom: 1px solid var(--border) }
.ua-table .c { text-align: right }
.mono { font-family: 'JetBrains Mono', monospace; font-size: 13px }
.muted { color: var(--muted) }
.me-tag { margin-left: 6px; font-size: 11px; font-weight: 700; color: var(--primary); background: var(--primary-dim); padding: 1px 6px; border-radius: 4px }
select { padding: 6px 10px; border: 1px solid var(--border2); border-radius: 8px; background: var(--bg2); color: var(--text); font-size: 13.5px; font-family: inherit; cursor: pointer }
select:disabled { opacity: .6; cursor: default }
.acts { white-space: nowrap }
.team-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-bottom: 12px }
.tf { padding: 6px 12px; border-radius: 99px; border: 1px solid var(--border2); background: var(--bg2); font-size: 13px; font-weight: 600; color: var(--text-sub); cursor: pointer; font-family: inherit }
.tf b { font-size: 12px; color: var(--muted); margin-left: 3px }
.tf:hover { background: var(--bg3) }
.tf.on { background: var(--primary); border-color: var(--primary); color: #fff }
.tf.on b { color: #fff; opacity: .8 }
.tf-manage { margin-left: auto; border: none; background: none; color: var(--primary); font-size: 13px; font-weight: 700; cursor: pointer; font-family: inherit }
.team-edit { background: var(--bg3); border-radius: 10px; padding: 12px; display: flex; flex-direction: column; gap: 8px; margin-bottom: 14px }
.te-row { display: flex; gap: 6px }
.te-row input { flex: 1; padding: 7px 10px; border: 1px solid var(--border2); border-radius: 8px; background: var(--bg2); font-size: 14px; color: var(--text); font-family: inherit; outline: none }
.te-row input:focus { border-color: var(--primary) }
.te-row button:disabled { opacity: .45; cursor: default }
.ua-empty { text-align: center; color: var(--muted); padding: 24px 0 !important }
.acts button + button { margin-left: 6px }
.edit { border: 1px solid var(--border2); background: var(--bg2); color: var(--text); font-size: 13px; font-weight: 600; padding: 6px 12px; border-radius: 8px; cursor: pointer; font-family: inherit }
.edit:hover { background: var(--bg3) }
.ua-overlay.top { z-index: 520 }
.ed-modal { width: 400px; max-width: 100%; background: var(--bg2); border-radius: 16px; padding: 24px; display: flex; flex-direction: column; gap: 14px; box-shadow: var(--shadow-lg) }
.ed-modal label { display: flex; flex-direction: column; gap: 6px; font-size: 13px; font-weight: 700; color: var(--text-sub) }
.ed-modal label small { font-weight: 500; color: var(--muted); font-size: 12px }
.ed-modal input, .ed-modal select { padding: 10px 12px; border: 1px solid var(--border2); border-radius: 9px; background: var(--bg3); font-size: 14.5px; color: var(--text); font-family: inherit; outline: none }
.ed-modal input:focus { border-color: var(--primary); background: var(--bg2) }
.ed-err { background: var(--red-dim); color: var(--red); font-size: 13px; font-weight: 600; padding: 9px 11px; border-radius: 8px }
.ed-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 4px }
.ed-cancel, .ed-save { padding: 9px 18px; border-radius: 9px; font-size: 14px; font-weight: 700; cursor: pointer; font-family: inherit }
.ed-cancel { border: 1px solid var(--border2); background: var(--bg2); color: var(--text-sub) }
.ed-save { border: none; background: var(--primary); color: #fff }
.ed-save:disabled { opacity: .7; cursor: wait }
.del { border: 1px solid var(--red-dim); background: var(--bg2); color: var(--red); font-size: 13px; font-weight: 600; padding: 6px 12px; border-radius: 8px; cursor: pointer; font-family: inherit }
.del:hover { background: var(--red-dim) }
</style>
