<template>
  <div class="login-page">
    <div class="login-card">
      <div class="brand">
        <span class="brand-mark"></span>
        <span class="brand-text">WBS Planner</span>
      </div>
      <h1 class="title">{{ mode === 'login' ? '로그인' : '회원가입' }}</h1>
      <p class="sub" v-if="mode === 'login'">팀 WBS와 일정을 보려면 로그인해 주세요.</p>
      <p class="sub" v-else>가입한 이름이 WBS 담당자 이름으로 쓰여요. 실명으로 적어 주세요.</p>

      <div v-if="notice" class="notice">{{ notice }}</div>

      <form @submit.prevent="submit" novalidate>
        <div class="field">
          <label for="lp-id">아이디</label>
          <input id="lp-id" v-model.trim="form.loginId" autocomplete="username" placeholder="영문·숫자 3자 이상" :disabled="busy" />
        </div>
        <div v-if="mode === 'signup'" class="field">
          <label for="lp-name">이름</label>
          <input id="lp-name" v-model.trim="form.name" autocomplete="name" placeholder="예: 홍길동" :disabled="busy" />
        </div>
        <div v-if="mode === 'signup'" class="field">
          <label for="lp-team">팀</label>
          <div class="team-select">
            <select id="lp-team" v-model="form.teamId" :disabled="busy || !teams.length">
              <option value="" disabled>{{ teams.length ? '팀을 선택하세요' : '팀 목록을 불러오는 중...' }}</option>
              <option v-for="t in teams" :key="t.id" :value="t.id">{{ t.name }}</option>
            </select>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
          </div>
          <span v-if="teamsError" class="team-empty">
            {{ teamsError }}
            <button type="button" class="retry" @click="loadTeams">다시 시도</button>
          </span>
        </div>
        <div class="field">
          <label for="lp-pw">비밀번호</label>
          <input id="lp-pw" v-model="form.password" type="password" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
                 placeholder="6자 이상" :disabled="busy" />
        </div>
        <div v-if="mode === 'signup'" class="field">
          <label for="lp-pw2">비밀번호 확인</label>
          <input id="lp-pw2" v-model="form.password2" type="password" autocomplete="new-password" placeholder="한 번 더 입력" :disabled="busy" />
        </div>

        <div v-if="error" class="error" role="alert">{{ error }}</div>

        <button class="submit" type="submit" :disabled="busy">
          <span v-if="busy" class="spin"></span>
          {{ busy ? '잠시만요...' : (mode === 'login' ? '로그인' : '가입하고 시작하기') }}
        </button>
      </form>

      <div class="switch">
        <template v-if="mode === 'login'">처음이신가요? <button @click="setMode('signup')">회원가입</button></template>
        <template v-else>이미 계정이 있나요? <button @click="setMode('login')">로그인</button></template>
      </div>
    </div>
  </div>
</template>

<script>
import { api } from '../api/index.js'
import { setSession } from '../auth.js'

export default {
  name: 'LoginPage',
  props: { notice: { type: String, default: '' } },
  emits: ['done'],
  data() {
    return { mode: 'login', busy: false, error: '', form: { loginId: '', name: '', password: '', password2: '', teamId: '' }, teams: [], teamsError: '' }
  },
  methods: {
    setMode(m) { this.mode = m; this.error = ''; if (m === 'signup' && !this.teams.length) this.loadTeams() },
    // 무료 서버가 깨어나는 동안 실패할 수 있어서 몇 번 더 시도
    async loadTeams() {
      this.teamsError = ''
      for (let i = 0; i < 4; i++) {
        try { this.teams = await api.getTeams(); return } catch (e) {
          if (i === 3) this.teamsError = `팀 목록을 못 불러왔어요 (${e.message})`
          else await new Promise(r => setTimeout(r, 4000))
        }
      }
    },
    validate() {
      const f = this.form
      if (!f.loginId) return '아이디를 입력해 주세요'
      if (this.mode === 'signup') {
        if (!/^[A-Za-z0-9_.-]{3,30}$/.test(f.loginId)) return '아이디는 영문·숫자 3~30자로 입력해 주세요'
        if (f.name.length < 2) return '이름을 입력해 주세요'
        if (!f.teamId) return '팀을 선택해 주세요'
        if (f.password.length < 6) return '비밀번호는 6자 이상이어야 해요'
        if (f.password !== f.password2) return '비밀번호 확인이 맞지 않아요'
      } else if (!f.password) return '비밀번호를 입력해 주세요'
      return ''
    },
    async submit() {
      this.error = this.validate()
      if (this.error) return
      this.busy = true
      try {
        const body = { loginId: this.form.loginId, password: this.form.password }
        const res = this.mode === 'login'
          ? await api.login(body)
          : await api.signup({ ...body, name: this.form.name, teamId: this.form.teamId })
        setSession(res.token, res.user)
        this.$emit('done', { user: res.user, isNew: this.mode === 'signup' })
      } catch (e) {
        this.error = e.message || '잠시 후 다시 시도해 주세요'
      } finally {
        this.busy = false
      }
    },
  },
}
</script>

<style scoped>
.login-page { min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 24px 16px; background: var(--bg) }
.login-card { width: 400px; max-width: 100%; background: var(--bg2); border: 1px solid var(--border); border-radius: 18px; padding: 36px 32px 28px; box-shadow: 0 10px 40px rgba(15,23,42,.06) }
.brand { display: flex; align-items: center; gap: 9px; margin-bottom: 26px }
.brand-mark { width: 22px; height: 22px; border-radius: 6px; border: 4px solid var(--primary); box-sizing: border-box }
.brand-text { font-size: 16px; font-weight: 800; color: var(--text); letter-spacing: -.02em }
.title { font-size: 24px; font-weight: 800; color: var(--text); margin: 0 0 6px; letter-spacing: -.03em }
.sub { font-size: 14px; color: var(--text-sub); margin: 0 0 22px; line-height: 1.55 }
.notice { background: var(--yellow-dim); color: var(--yellow); font-size: 13.5px; font-weight: 600; padding: 10px 12px; border-radius: 9px; margin-bottom: 16px }
.field { display: flex; flex-direction: column; gap: 6px; margin-bottom: 14px }
.field label { font-size: 13px; font-weight: 700; color: var(--text-sub) }
.field input {
  padding: 12px 14px; border: 1px solid var(--border2); border-radius: 10px; background: var(--bg3);
  font-size: 15px; color: var(--text); font-family: inherit; outline: none; transition: border-color .15s, background .15s;
}
.field input:focus { border-color: var(--primary); background: var(--bg2) }
.team-select { position: relative }
.team-select select {
  width: 100%; appearance: none; -webkit-appearance: none; padding: 12px 40px 12px 14px;
  border: 1px solid var(--border2); border-radius: 10px; background: var(--bg3);
  font-size: 15px; color: var(--text); font-family: inherit; outline: none; cursor: pointer;
}
.team-select select:focus { border-color: var(--primary); background: var(--bg2) }
.team-select select:invalid, .team-select select option[value=""] { color: var(--muted) }
.team-select select:disabled { cursor: default; opacity: .7 }
.team-select svg { position: absolute; right: 14px; top: 50%; transform: translateY(-50%); color: var(--text-sub); pointer-events: none }
.team-empty { font-size: 13px; color: var(--muted); padding: 8px 0; line-height: 1.6 }
.retry { margin-left: 6px; border: none; background: none; color: var(--primary); font-weight: 700; font-size: 13px; cursor: pointer; font-family: inherit; padding: 0 }
.error { background: var(--red-dim); color: var(--red); font-size: 13.5px; font-weight: 600; padding: 10px 12px; border-radius: 9px; margin: 2px 0 12px }
.submit {
  width: 100%; display: flex; align-items: center; justify-content: center; gap: 8px; margin-top: 6px;
  padding: 14px; border: none; border-radius: 11px; background: var(--primary); color: #fff;
  font-size: 15.5px; font-weight: 700; cursor: pointer; font-family: inherit;
}
.submit:hover:not(:disabled) { background: var(--primary-hover) }
.submit:disabled { opacity: .7; cursor: wait }
.spin { width: 14px; height: 14px; border: 2px solid rgba(255,255,255,.5); border-top-color: #fff; border-radius: 50%; animation: sp .7s linear infinite }
@keyframes sp { to { transform: rotate(360deg) } }
.switch { margin-top: 20px; text-align: center; font-size: 14px; color: var(--text-sub) }
.switch button { border: none; background: none; color: var(--primary); font-weight: 700; font-size: 14px; cursor: pointer; font-family: inherit; padding: 0 2px }
</style>
