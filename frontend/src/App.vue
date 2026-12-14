<template>
  <div class="app">
    <!-- 로그인 확인 전 -->
    <div v-if="!authReady" class="auth-wait"><div class="waking-spinner"></div><div v-if="serverWaking" class="waking-sub">서버 연결 중이에요. 최초 접속 시 30초쯤 걸려요</div></div>
    <!-- 로그인 화면 -->
    <login-page v-else-if="!user" :notice="loginNotice" @done="onLogin" />

    <template v-else>
    <!-- 서버 연결 중 -->
    <div v-if="serverWaking" class="waking-overlay">
      <div class="waking-box">
        <div class="waking-spinner"></div>
        <div class="waking-title">서버 연결 중</div>
        <div class="waking-sub">최초 접속 시 잠시 걸립니다 (약 30초)</div>
      </div>
    </div>

    <header class="gnb" :class="{ scrolled }">
      <div class="gnb-inner">
        <div class="logo" @click="goHome">
          <span class="logo-mark">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><rect x="2" y="3" width="7" height="2.4" rx="1.2" fill="#fff"/><rect x="5" y="6.8" width="8" height="2.4" rx="1.2" fill="#fff" opacity=".85"/><rect x="3.5" y="10.6" width="5" height="2.4" rx="1.2" fill="#fff" opacity=".7"/></svg>
          </span>
          <span class="logo-text">WBS Planner</span>
        </div>
        <nav class="gnb-nav" ref="gnbNav">
          <span class="gnb-pill" :style="pillStyle"></span>
          <button class="gnb-item" :class="{active: view==='home'}" @click="goHome">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/></svg>
            <span>홈</span>
          </button>
          <button class="gnb-item" :class="{active: view==='list' || view==='detail'}" @click="goList">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round"><path d="M4 6h9M8 12h12M6 18h8"/></svg>
            <span>WBS 보드</span>
          </button>
          <button class="gnb-item" :class="{active: view==='calendar'}" @click="goPage('calendar')">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>
            <span>캘린더</span>
          </button>
        </nav>
        <div class="gnb-right">
          <span class="last-saved" v-if="lastSaved">{{ lastSaved }}</span>
          <button class="icon-btn theme-btn" @click="toggleTheme" :title="theme==='dark'?'라이트 모드':'다크 모드'">
            <svg v-if="theme==='dark'" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
            <svg v-else width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
          </button>
          <div class="user-wrap" ref="userWrap">
            <button class="user-btn" @click="userMenu = !userMenu" :aria-expanded="userMenu">
              <avatar-stack :value="user.name" :size="26" />
              <span class="user-name">{{ user.name }}</span>
              <svg class="user-caret" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
            </button>
            <div v-if="userMenu" class="user-menu">
              <div class="um-head">
                <div class="um-name">{{ user.name }} <span class="role-tag" :class="'rt-' + user.role">{{ user.roleLabel }}</span></div>
                <div class="um-id">{{ user.loginId }} · {{ user.roleLabel }}</div>
              </div>
              <button class="um-item" @click="userMenu = false; showUsers = true">{{ admin ? '팀원 관리' : '팀원 목록' }}</button>
              <button class="um-item" @click="userMenu = false; showPw = true">비밀번호 변경</button>
              <div class="um-div"></div>
              <button class="um-item danger" @click="logout">로그아웃</button>
            </div>
          </div>
        </div>
      </div>
    </header>

    <main class="view-wrap">
    <transition name="page" mode="out-in">
    <!-- 홈 -->
    <home-view v-if="view==='home'" key="home" :projects="projects" :loading="projectsLoading" :user-name="authUserName"
      @open-board="openBoard" @new="showProjectForm=true" @go="goPage" />

    <w-b-s-list v-else-if="view==='list'" key="list" :projects="projects" :loading="projectsLoading"
      @select="selectProject" @new="showProjectForm=true" @edit="editProj" @delete="deleteProject"
      @toast="showToast" @refresh="loadProjects" />
    <w-b-s-detail v-else-if="view==='detail' && selectedProject" key="detail" :project="selectedProject" :logs="logs"
      @back="goList" @edit-project="editProj" @toast="showToast" @reload-logs="loadLogs" @refresh-projects="loadProjects" />
    <team-calendar v-else-if="view==='calendar'" key="calendar" @toast="showToast" />
    </transition>
    </main>

    <project-form v-model="showProjectForm" :edit-project="editingProject" @save="saveProject" @delete="deleteProject" />

    <user-admin v-model="showUsers" @toast="showToast" />

    <!-- 비밀번호 변경 -->
    <div v-if="showPw" class="pw-overlay" @click.self="showPw = false">
      <form class="pw-modal" @submit.prevent="savePw">
        <div class="pw-title">비밀번호 변경</div>
        <label>현재 비밀번호<input type="password" v-model="pw.cur" autocomplete="current-password" /></label>
        <label>새 비밀번호 (6자 이상)<input type="password" v-model="pw.next" autocomplete="new-password" /></label>
        <div v-if="pw.error" class="pw-err">{{ pw.error }}</div>
        <div class="pw-actions">
          <button type="button" class="btn btn-ghost" @click="showPw = false">취소</button>
          <button type="submit" class="btn btn-primary" :disabled="pw.busy">{{ pw.busy ? '저장 중...' : '변경' }}</button>
        </div>
      </form>
    </div>
    </template>

    <div class="toast-wrap">
      <div v-for="t in toasts" :key="t.id" class="toast" :class="'toast-'+t.type">{{ t.msg }}</div>
    </div>
  </div>
</template>

<script>
import { api } from './api/index.js'
import WBSList           from './components/WBSList.vue'
import HomeView          from './components/HomeView.vue'
import WBSDetail         from './components/WBSDetail.vue'
import ProjectForm       from './components/ProjectForm.vue'
import TeamCalendar      from './components/TeamCalendar.vue'
import LoginPage         from './components/LoginPage.vue'
import UserAdmin         from './components/UserAdmin.vue'
import AvatarStack       from './components/AvatarStack.vue'
import { auth, getToken, clearSession, canEdit, isAdmin } from './auth.js'

const STATUS_LABEL = {
  done: '완료', progress: '진행중', risk: '리스크', overdue: '지연', pending: '대기'
}

export default {
  name: 'App',
  components: { WBSList, HomeView, WBSDetail, ProjectForm, TeamCalendar, LoginPage, UserAdmin, AvatarStack },
  data() {
    return {
      view: 'home', scrolled: false, pillStyle: { opacity: 0 },
      projects: [], selectedProject: null, logs: [],
      showProjectForm: false, editingProject: null,
      lastSaved: '', toasts: [],
      theme: 'light',
      projectsLoading: true,
      serverWaking: false,
      authReady: false, loginNotice: '', userMenu: false, showUsers: false,
      showPw: false, pw: { cur: '', next: '', error: '', busy: false },
    }
  },
  computed: {
    authUserName() { return (auth.user && auth.user.name) || '' },
    user()   { return auth.user },
    editor() { return canEdit() },
    admin()  { return isAdmin() },
    totalTasks()   { return this.projects.reduce((s, p) => s + (p.total || 0), 0) },
    overdueCount() { return this.projects.reduce((s, p) => s + (p.overdue || 0), 0) },
    activeProjects() {
      // 완료 제외, 진행중/리스크/지연/대기 중에서 최근 등록 or 마감 임박 순으로 최대 6개
      const ordered = [...this.projects]
        .filter(p => p.status !== 'done')
        .sort((a, b) => {
          const order = { overdue: 0, risk: 1, progress: 2, pending: 3 }
          const diff = (order[a.status] ?? 9) - (order[b.status] ?? 9)
          if (diff !== 0) return diff
          return (a.endDate || '').localeCompare(b.endDate || '')
        })
      return ordered.slice(0, 6)
    },
  },
  async mounted() {
    let savedTheme = 'light'
    try { savedTheme = localStorage.getItem('wbs-theme') || 'light' } catch (e) { /* 무시 */ }
    this.setTheme(savedTheme)
    window.addEventListener('hashchange', this.onHashChange)
    window.addEventListener('wbs-auth-expired', this.onAuthExpired)
    document.addEventListener('click', this.closeUserMenu)
    window.addEventListener('scroll', this.onScroll, { passive: true })
    window.addEventListener('resize', this.movePill)
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => this.movePill())
    this.$nextTick(this.movePill)
    // 저장된 로그인 확인 (서버가 잠들어 있으면 깨우는 동안 안내)
    if (getToken()) {
      const wakeTimer = setTimeout(() => { this.serverWaking = true }, 3000)
      try { auth.user = await api.me() }
      catch (e) { if (e.status !== 401) this.loginNotice = '서버에 연결하지 못했어요. 잠시 후 다시 로그인해 주세요.'; clearSession() }
      finally { clearTimeout(wakeTimer); this.serverWaking = false }
    }
    this.authReady = true
    if (auth.user) await this.startApp()
  },
  beforeUnmount() {
    window.removeEventListener('hashchange', this.onHashChange)
    window.removeEventListener('wbs-auth-expired', this.onAuthExpired)
    document.removeEventListener('click', this.closeUserMenu)
    window.removeEventListener('scroll', this.onScroll)
    window.removeEventListener('resize', this.movePill)
  },
  watch: {
    view() { this.$nextTick(this.movePill) },
    user(v) { if (v) this.$nextTick(this.movePill) },
  },
  methods: {
    onScroll() { this.scrolled = window.scrollY > 4 },
    // 선택된 메뉴 뒤 흰 알약을 미끄러지듯 옮김
    movePill() {
      const nav = this.$refs.gnbNav
      const el = nav && nav.querySelector('.gnb-item.active')
      if (!el) { this.pillStyle = { opacity: 0 }; return }
      const first = this.pillStyle.opacity === 0
      this.pillStyle = { opacity: 1, width: el.offsetWidth + 'px', transform: `translateX(${el.offsetLeft}px)`, transition: first ? 'none' : undefined }
    },
    async startApp() {
      if (!location.hash || location.hash === '#') location.hash = 'home'
      this.applyHash()
      await this.loadWithWakeup()
      await this.loadLogs()
    },
    async onLogin({ user, isNew }) {
      this.loginNotice = ''
      this.showToast({ msg: isNew ? `${user.name} 님, 가입을 환영해요` + (user.role === 'admin' ? ' (첫 가입자라 관리자예요)' : '') : `${user.name} 님, 반가워요`, type: 'ok' })
      await this.startApp()
    },
    onAuthExpired(e) {
      this.loginNotice = (e && e.detail) || '다시 로그인해 주세요'
      this.userMenu = false; this.showUsers = false; this.showPw = false
    },
    logout() {
      clearSession()
      this.userMenu = false
      this.projects = []; this.selectedProject = null
      this.loginNotice = ''
      location.hash = 'home'
    },
    closeUserMenu(e) {
      if (this.userMenu && this.$refs.userWrap && !this.$refs.userWrap.contains(e.target)) this.userMenu = false
    },
    async savePw() {
      const p = this.pw
      p.error = ''
      if (p.next.length < 6) { p.error = '새 비밀번호는 6자 이상이어야 해요'; return }
      p.busy = true
      try {
        await api.changePassword({ currentPassword: p.cur, newPassword: p.next })
        this.showPw = false
        this.pw = { cur: '', next: '', error: '', busy: false }
        this.showToast({ msg: '비밀번호를 바꿨어요', type: 'ok' })
      } catch (e) { p.error = e.message } finally { p.busy = false }
    },
    async loadWithWakeup() {
      const wakeTimer = setTimeout(() => { this.serverWaking = true }, 3000)
      try { await this.loadProjects() }
      finally { clearTimeout(wakeTimer); this.serverWaking = false }
    },
    async loadProjects() {
      this.projectsLoading = true
      try {
        this.projects = await api.getProjects()
        this.lastSaved = new Date().toLocaleTimeString('ko', { hour:'2-digit', minute:'2-digit' }) + ' 저장됨'
        if (this.selectedProject) {
          const updated = this.projects.find(p => p.id === this.selectedProject.id)
          if (updated) this.selectedProject = updated
        }
      } catch(e) { console.error(e) }
      finally { this.projectsLoading = false }
    },
    async loadLogs() { try { this.logs = await api.getLogs() } catch(e) {} },
    selectProject(proj) { this.selectedProject = proj; this.view = 'detail'; location.hash = 'detail' },
    goHome()      { this.view = 'home'; this.selectedProject = null; location.hash = 'home' },
    openBoard(id) {
      try { sessionStorage.setItem('wbs-board-project', id || 'all') } catch (e) { /* 무시 */ }
      this.goList()
    },
    goList()      { this.view = 'list'; this.selectedProject = null; location.hash = 'list' },
    goPage(page)  { this.view = page;  this.selectedProject = null; location.hash = page  },
    onHashChange() {
      const hash = location.hash.replace('#', '') || 'home'
      const valid = ['home','list','detail','calendar']
      if (valid.includes(hash)) {
        if (hash === 'detail' && !this.selectedProject) { this.view = 'list'; location.hash = 'list' }
        else { this.view = hash; if (hash !== 'detail') this.selectedProject = null }
      } else { this.view = 'home'; location.hash = 'home' }
    },
    applyHash() {
      const hash = location.hash.replace('#', '') || 'home'
      const valid = ['home','list','detail','calendar']
      if (valid.includes(hash) && hash !== 'detail') this.view = hash
      else { this.view = 'home'; location.hash = 'home' }
    },
    editProj(proj) { this.editingProject = {...proj}; this.showProjectForm = true },
    async saveProject(form) {
      if (form.id) {
        await api.updateProject(form.id, form)
        this.showToast({ msg: '프로젝트가 수정되었습니다', type: 'ok' })
        if (this.selectedProject?.id === form.id) this.selectedProject = { ...this.selectedProject, ...form }
      } else {
        await api.createProject(form)
        this.showToast({ msg: '프로젝트가 등록되었습니다', type: 'ok' })
      }
      this.showProjectForm = false; this.editingProject = null
      await this.loadProjects()
    },
    async deleteProject(id) {
      try {
        await api.deleteProject(id)
        this.showProjectForm = false; this.editingProject = null
        this.showToast({ msg: '프로젝트가 삭제되었습니다', type: 'info' })
        if (this.selectedProject?.id === id) this.goList()
        await this.loadProjects()
      } catch(e) { this.showToast({ msg: '삭제 실패: ' + e.message, type: 'err' }) }
    },
    showToast({ msg, type='info' }) {
      const id = Date.now()
      this.toasts.push({ id, msg, type })
      setTimeout(() => { this.toasts = this.toasts.filter(t => t.id !== id) }, 5000)
    },
    statusLabel(s) { return STATUS_LABEL[s] || '대기' },
    toggleTheme() { this.setTheme(this.theme==='dark' ? 'light' : 'dark') },
    setTheme(t) {
      this.theme = t
      document.documentElement.setAttribute('data-theme', t)
      try { localStorage.setItem('wbs-theme', t) } catch (e) { /* 무시 */ }
    },
    // 홈 미니 간트: 오늘 기준 ±7일 창에서 프로젝트의 시작~마감 구간을 바로 표시
    miniGantt(project) {
      if (!project.endDate) return []
      const today = new Date(); today.setHours(0,0,0,0)
      const startWin = new Date(today); startWin.setDate(today.getDate() - 7)
      const endWin   = new Date(today); endWin.setDate(today.getDate() + 7)
      const WIN_MS = endWin - startWin
      const toDate = s => s ? new Date(s) : null
      const start = toDate(project.startDate) || startWin
      const end   = toDate(project.endDate)   || endWin
      // 창 밖 구간은 잘라냄
      const vs = start < startWin ? startWin : start
      const ve = end   > endWin   ? endWin   : end
      if (ve < startWin || vs > endWin) return []
      const left = ((vs - startWin) / WIN_MS) * 100
      const width = Math.max(4, ((ve - vs) / WIN_MS) * 100)
      const status = project.status || 'pending'
      return [{
        left, width,
        cls: 'gb-' + status,
        title: `${project.startDate || '-'} ~ ${project.endDate || '-'}`,
      }]
    },
  }
}
</script>

<style>
@import url('https://fonts.googleapis.com/css2?family=Pretendard:wght@400;500;600;700;800&family=Noto+Sans+KR:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable.css');
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}

/* ── 라이트 모드 (토스 톤 — 블루 포인트) ── */
:root{
  --bg:#f2f4f6;
  --bg2:#ffffff;
  --bg3:#f9fafb;
  --bg4:#e5e8eb;
  --primary:#3182f6;
  --primary-dim:#e8f3ff;
  --primary-hover:#1b64da;
  --primary-soft:#4593fc;
  --amber:#3182f6;          /* legacy alias → primary */
  --amber-dim:#e8f3ff;
  --blue:#3182f6;
  --blue-dim:#e8f3ff;
  --green:#00c73c;
  --green-dim:#e0f5e4;
  --red:#f04452;
  --red-dim:#fce8e9;
  --yellow:#f59f00;
  --yellow-dim:#fff5db;
  --purple:#6b7cff;
  --purple-dim:#edf0ff;
  --text:#191f28;
  --text-sub:#4e5968;
  --muted:#8b95a1;
  --faint:#c9ced6;
  --border:#e5e8eb;
  --border2:#d1d6db;
  --shadow-sm:0 1px 2px rgba(0,27,55,.05);
  --shadow-md:0 4px 12px rgba(0,27,55,.08);
  --shadow-lg:0 12px 32px rgba(0,27,55,.12);
}

/* ── 다크 모드 ── */
:root[data-theme="dark"]{
  --bg:#17171b;
  --bg2:#1f2026;
  --bg3:#2a2b31;
  --bg4:#363740;
  --primary:#4593fc;
  --primary-dim:rgba(69,147,252,.14);
  --primary-hover:#6ba6fc;
  --primary-soft:#6ba6fc;
  --amber:#4593fc;
  --amber-dim:rgba(69,147,252,.14);
  --blue:#4593fc;
  --blue-dim:rgba(69,147,252,.14);
  --green:#2fc36a;
  --green-dim:rgba(47,195,106,.14);
  --red:#f26d78;
  --red-dim:rgba(242,109,120,.14);
  --yellow:#f5b544;
  --yellow-dim:rgba(245,181,68,.14);
  --purple:#8792ff;
  --purple-dim:rgba(135,146,255,.14);
  --text:#e8e8ea;
  --text-sub:#b0b5bc;
  --muted:#8b95a1;
  --faint:#4a4b53;
  --border:#2e2f35;
  --border2:#404149;
  --shadow-sm:0 1px 2px rgba(0,0,0,.3);
  --shadow-md:0 4px 12px rgba(0,0,0,.4);
  --shadow-lg:0 12px 32px rgba(0,0,0,.5);
}

html{scroll-behavior:smooth}
body{
  background:var(--bg);
  color:var(--text);
  font-family:'Pretendard Variable', Pretendard, 'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif;
  font-size:15px;
  line-height:1.6;
  min-height:100vh;
  transition:background .3s,color .3s;
  -webkit-font-smoothing:antialiased;
  letter-spacing:-.01em;
}
.app{display:grid;grid-template-rows:auto 1fr;grid-template-columns:minmax(0,1fr);min-height:100vh;background:color-mix(in srgb, var(--primary) 9%, var(--bg))}

/* ── GNB: 반투명 상단 막대 ── */
.gnb{
  height:60px;position:sticky;top:0;z-index:100;
  /* 평소엔 페이지 배경과 이어지게 경계 없이, 스크롤하면 반투명 유리 + 옅은 그림자 */
  background:color-mix(in srgb, var(--primary) 9%, var(--bg));
  transition:background .25s, box-shadow .25s;
}
.gnb.scrolled{
  background:color-mix(in srgb, color-mix(in srgb, var(--primary) 9%, var(--bg)) 62%, transparent);
  -webkit-backdrop-filter:saturate(170%) blur(20px);backdrop-filter:saturate(170%) blur(20px);
  box-shadow:0 1px 0 color-mix(in srgb, var(--text) 6%, transparent), 0 6px 20px rgba(15,23,42,.05);
}
.view-wrap{min-width:0}
.page-enter-active{transition:opacity .22s ease, transform .26s cubic-bezier(.2,.8,.2,1)}
.page-leave-active{transition:opacity .12s ease}
.page-enter-from{opacity:0;transform:translateY(8px)}
.page-leave-to{opacity:0}
@media (prefers-reduced-motion: reduce){.page-enter-active,.page-leave-active{transition:none}.page-enter-from{transform:none}}
.gnb-inner{height:100%;padding:0 3%;display:flex;align-items:center;gap:28px}
.logo{display:flex;align-items:center;gap:10px;font-size:16px;font-weight:800;color:var(--text);letter-spacing:-.03em;white-space:nowrap;cursor:pointer;user-select:none}
.logo-mark{
  width:28px;height:28px;border-radius:8px;flex-shrink:0;
  display:flex;align-items:center;justify-content:center;
  background:linear-gradient(145deg, color-mix(in srgb, var(--primary) 70%, #7cc4ff), var(--primary));
  box-shadow:0 2px 6px color-mix(in srgb, var(--primary) 35%, transparent), inset 0 1px 0 rgba(255,255,255,.25);
}
.gnb-nav{position:relative;display:flex;align-items:center;gap:2px;padding:3px;border-radius:12px;background:color-mix(in srgb, var(--text) 5%, transparent)}
.gnb-pill{position:absolute;top:3px;left:0;height:34px;border-radius:9px;background:var(--bg2);box-shadow:0 1px 3px rgba(15,23,42,.12),0 0 0 .5px rgba(15,23,42,.06);transition:transform .38s cubic-bezier(.3,.8,.25,1), width .38s cubic-bezier(.3,.8,.25,1);pointer-events:none}
.gnb-item{
  display:inline-flex;align-items:center;gap:7px;height:34px;padding:0 14px;border:none;border-radius:9px;background:none;
  font-size:14px;font-weight:600;color:var(--text-sub);font-family:inherit;cursor:pointer;white-space:nowrap;letter-spacing:-.01em;
  position:relative;z-index:1;transition:color .25s;
}
.gnb-item svg{opacity:.75}
.gnb-item:hover{color:var(--text)}
.gnb-item.active{color:var(--text)}
.gnb-item svg{transition:color .25s,opacity .25s}
.gnb-item.active svg{opacity:1;color:var(--primary)}
.gnb-right{display:flex;align-items:center;justify-content:flex-end;gap:6px;margin-left:auto}
.auth-wait{min-height:100vh;display:flex;flex-direction:column;gap:14px;align-items:center;justify-content:center}
.user-wrap{position:relative}
.user-btn{display:flex;align-items:center;gap:8px;height:38px;padding:0 10px 0 5px;border:none;border-radius:99px;background:none;cursor:pointer;font-family:inherit;color:var(--muted)}
.user-btn:hover{background:color-mix(in srgb, var(--text) 5%, transparent)}
.user-caret{flex-shrink:0}
.user-name{font-size:14px;font-weight:700;color:var(--text)}
.role-tag{font-size:11px;font-weight:700;padding:2px 7px;border-radius:5px;background:var(--bg4);color:var(--text-sub)}
.rt-admin{background:var(--primary-dim);color:var(--primary)}
.rt-pm{background:var(--green-dim);color:var(--green)}
.user-menu{position:absolute;right:0;top:calc(100% + 8px);width:220px;background:var(--bg2);border:1px solid var(--border2);border-radius:12px;box-shadow:var(--shadow-lg);padding:6px;z-index:300}
.um-head{padding:10px 10px 8px}
.um-name{font-size:15px;font-weight:800;color:var(--text);display:flex;align-items:center;gap:7px}
.um-id{font-size:12.5px;color:var(--muted);margin-top:2px}
.um-item{width:100%;text-align:left;border:none;background:none;padding:9px 10px;border-radius:8px;font-size:14px;font-weight:500;color:var(--text);cursor:pointer;font-family:inherit}
.um-item:hover{background:var(--bg3)}
.um-item.danger{color:var(--red)}
.um-div{height:1px;background:var(--border);margin:4px 0}
.pw-overlay{position:fixed;inset:0;background:rgba(15,23,42,.45);backdrop-filter:blur(4px);z-index:500;display:flex;align-items:center;justify-content:center;padding:20px}
.pw-modal{width:380px;max-width:100%;background:var(--bg2);border-radius:16px;padding:24px;display:flex;flex-direction:column;gap:14px;box-shadow:var(--shadow-lg)}
.pw-title{font-size:18px;font-weight:800;color:var(--text)}
.pw-modal label{display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:700;color:var(--text-sub)}
.pw-modal input{padding:11px 13px;border:1px solid var(--border2);border-radius:9px;background:var(--bg3);font-size:14.5px;color:var(--text);font-family:inherit;outline:none}
.pw-modal input:focus{border-color:var(--primary);background:var(--bg2)}
.pw-err{background:var(--red-dim);color:var(--red);font-size:13px;font-weight:600;padding:9px 11px;border-radius:8px}
.pw-actions{display:flex;justify-content:flex-end;gap:8px}
.last-saved{font-size:12.5px;color:var(--muted);white-space:nowrap;margin-right:4px;font-variant-numeric:tabular-nums}
.icon-btn{
  background:transparent;border:1px solid transparent;
  color:var(--muted);border-radius:10px;
  width:34px;height:34px;
  display:flex;align-items:center;justify-content:center;
  cursor:pointer;transition:all .15s;
}
.icon-btn:hover{background:color-mix(in srgb, var(--text) 5%, transparent);color:var(--text)}

/* ── 공통 버튼 ── */
.btn{
  display:inline-flex;align-items:center;gap:6px;
  padding:9px 16px;border-radius:9px;
  font-size:13px;font-family:inherit;
  cursor:pointer;border:none;
  transition:all .15s;
  font-weight:600;letter-spacing:-.01em;
}
.btn-primary{background:var(--primary);color:#fff}
.btn-primary:hover{background:var(--primary-hover)}
.btn-ghost{background:var(--bg2);color:var(--text-sub);border:1px solid var(--border2)}
.btn-ghost:hover{background:var(--bg3);color:var(--text)}
.btn-sm{padding:7px 13px;font-size:12px}
.btn-outline{
  background:var(--bg2);color:var(--text-sub);
  border:1px solid var(--border2);
  padding:9px 16px;font-size:13px;font-weight:600;
  border-radius:9px;cursor:pointer;font-family:inherit;
  transition:all .15s;letter-spacing:-.01em;
}
.btn-outline:hover{border-color:var(--primary);color:var(--primary);background:var(--primary-dim)}

/* ── 홈 ── */
.home-page{overflow-y:auto;min-height:calc(100vh - 56px);background:var(--bg)}
.home-inner{max-width:1400px;margin:0 auto;padding:48px 32px 40px}

/* 히어로 */
.hero{margin-bottom:48px}
.hero-title{
  font-size:24px;font-weight:800;
  line-height:1.4;letter-spacing:-.02em;
  color:var(--text);
  margin-bottom:12px;
  word-break:keep-all;
}
.hero-desc{
  font-size:14px;color:var(--text-sub);
  line-height:1.7;
  margin-bottom:28px;font-weight:500;
  max-width:680px;word-break:keep-all;
}

.hero-stats{
  display:flex;align-items:stretch;gap:0;
  background:var(--bg2);
  border:1px solid var(--border);
  border-radius:12px;
  padding:18px 24px;
}
.stat{
  display:flex;flex-direction:column;gap:5px;
  padding-right:40px;margin-right:40px;
  border-right:1px solid var(--border);
}
.stat:last-child{border-right:none;padding-right:0;margin-right:0}
.stat-num{
  font-size:24px;font-weight:800;
  font-family:'Pretendard Variable', Pretendard, sans-serif;
  color:var(--primary);
  letter-spacing:-.03em;
  line-height:1;
}
.stat-warn{color:var(--red)}
.stat-label{font-size:12px;color:var(--text-sub);font-weight:500}

/* 현재 작업 중 */
.active-section{margin-bottom:48px}
.section-head{
  display:flex;justify-content:space-between;align-items:flex-end;
  margin-bottom:18px;flex-wrap:wrap;gap:12px;
}
.section-title{
  font-size:17px;font-weight:800;
  letter-spacing:-.02em;color:var(--text);
  line-height:1.3;
  margin-bottom:5px;
}
.section-sub{
  font-size:13px;color:var(--text-sub);
  line-height:1.6;font-weight:500;
}

.active-grid{
  display:grid;
  grid-template-columns:repeat(2, 1fr);
  gap:14px;
}

.active-card{
  background:var(--bg2);
  border:1px solid var(--border);
  border-radius:12px;
  padding:20px 22px;
  cursor:pointer;
  transition:all .2s;
  display:flex;flex-direction:column;gap:14px;
}
.active-card:hover{
  border-color:var(--primary);
  box-shadow:var(--shadow-md);
  transform:translateY(-1px);
}
.ac-head{display:flex;justify-content:space-between;align-items:center;gap:10px}
.ac-title{
  display:flex;align-items:center;gap:8px;
  font-size:14px;font-weight:700;
  color:var(--text);
  letter-spacing:-.02em;
  word-break:keep-all;
  flex:1;
}
.ac-dot{width:8px;height:8px;border-radius:50%;flex-shrink:0}
.ac-dot-done{background:var(--green)}
.ac-dot-progress{background:var(--primary)}
.ac-dot-risk{background:var(--yellow)}
.ac-dot-overdue{background:var(--red)}
.ac-dot-pending{background:var(--faint)}

.ac-badge{
  padding:3px 9px;border-radius:6px;
  font-size:11px;font-weight:700;
  letter-spacing:-.01em;
  white-space:nowrap;
}
.ac-badge-done{background:var(--green-dim);color:var(--green)}
.ac-badge-progress{background:var(--primary-dim);color:var(--primary)}
.ac-badge-risk{background:var(--yellow-dim);color:var(--yellow)}
.ac-badge-overdue{background:var(--red-dim);color:var(--red)}
.ac-badge-pending{background:var(--bg3);color:var(--muted)}

.ac-meta{
  display:flex;align-items:center;gap:5px;flex-wrap:wrap;
  font-size:12px;color:var(--text-sub);font-weight:500;
}
.ac-sep{color:var(--faint)}

.ac-progress{display:flex;flex-direction:column;gap:5px}
.ac-progress-head{display:flex;justify-content:space-between;align-items:center}
.ac-progress-label{font-size:12px;color:var(--muted);font-weight:500}
.ac-progress-val{font-size:13px;color:var(--text);font-weight:700;font-family:'Pretendard Variable',sans-serif}
.ac-progress-bar{
  height:7px;background:var(--bg3);
  border-radius:100px;overflow:hidden;
}
.ac-progress-fill{
  height:100%;background:var(--primary);
  border-radius:100px;transition:width .4s;
}

/* 미니 간트 */
.ac-mini-gantt{
  padding-top:12px;
  border-top:1px solid var(--border);
}
.ac-gantt-label{font-size:11px;color:var(--muted);margin-bottom:7px;font-weight:500}
.ac-gantt-track{
  position:relative;
  height:16px;
  background:var(--bg3);
  border-radius:4px;
  overflow:hidden;
}
.ac-gantt-bar{
  position:absolute;top:3px;bottom:3px;
  border-radius:3px;
  min-width:3px;
}
.gb-progress{background:var(--primary)}
.gb-risk{background:var(--yellow)}
.gb-overdue{background:var(--red)}
.gb-done{background:var(--green)}
.gb-pending{background:var(--faint)}

.ac-gantt-today{
  position:absolute;
  top:-2px;bottom:-2px;
  left:50%;
  width:2px;
  background:var(--text);
  opacity:.7;
  transform:translateX(-1px);
}
.ac-gantt-axis{
  display:flex;justify-content:space-between;
  margin-top:6px;
  font-size:11px;color:var(--muted);
  font-family:'JetBrains Mono',monospace;
}

/* 스켈레톤 */
.skeleton-list{display:grid;grid-template-columns:repeat(2,1fr);gap:16px}
.skeleton-card{
  height:200px;
  background:var(--bg2);
  border:1px solid var(--border);
  border-radius:14px;
  position:relative;overflow:hidden;
}
.skeleton-card::after{
  content:'';position:absolute;inset:0;
  background:linear-gradient(90deg, transparent, var(--bg3), transparent);
  animation:shimmer 1.4s infinite;
}
@keyframes shimmer{0%{transform:translateX(-100%)}100%{transform:translateX(100%)}}

.empty-state{
  text-align:center;padding:48px 24px;
  background:var(--bg2);border:1px dashed var(--border2);
  border-radius:12px;
}
.empty-icon{font-size:32px;margin-bottom:10px}
.empty-title{font-size:14px;font-weight:700;color:var(--text);margin-bottom:5px}
.empty-sub{font-size:12px;color:var(--text-sub)}

/* 기능 섹션 */
.features{margin-bottom:48px}
.features-head{margin-bottom:18px}

.feature-grid{
  display:grid;
  grid-template-columns:repeat(3,1fr);
  gap:14px;
}

.feature-card{
  background:var(--bg2);
  border:1px solid var(--border);
  border-radius:12px;
  padding:22px 20px;
  cursor:pointer;
  transition:all .2s;
  display:flex;flex-direction:column;
  gap:10px;
}
.feature-card:hover{
  border-color:var(--primary);
  transform:translateY(-2px);
  box-shadow:var(--shadow-md);
}

.feature-num{
  font-size:11px;font-weight:700;
  color:var(--primary);
  font-family:'JetBrains Mono',monospace;
  letter-spacing:.08em;
}
.feature-title{
  font-size:15px;font-weight:700;
  color:var(--text);
  letter-spacing:-.02em;
  line-height:1.3;
  margin-bottom:3px;
}
.feature-desc{
  font-size:13px;color:var(--text-sub);
  line-height:1.65;word-break:keep-all;
  flex:1;font-weight:500;
}
.feature-link{
  font-size:13px;font-weight:600;
  color:var(--primary);
  margin-top:6px;
  letter-spacing:-.01em;
}

/* 푸터 */
.footer{
  display:flex;align-items:center;justify-content:space-between;
  padding:22px 0;
  border-top:1px solid var(--border);
  font-size:12px;color:var(--muted);font-weight:500;
}
.footer-right{display:flex;align-items:center;gap:8px}
.footer-dot{
  width:7px;height:7px;border-radius:50%;
  background:var(--green);
}

/* ── 서버 깨우기 ── */
.waking-overlay{
  position:fixed;inset:0;
  background:rgba(0,0,0,.5);
  backdrop-filter:blur(8px);
  z-index:500;
  display:flex;align-items:center;justify-content:center;
}
.waking-box{
  background:var(--bg2);
  border:1px solid var(--border);
  border-radius:16px;
  padding:40px 56px;
  text-align:center;
  display:flex;flex-direction:column;align-items:center;
  gap:14px;
  box-shadow:var(--shadow-lg);
}
.waking-spinner{
  width:34px;height:34px;
  border:3px solid var(--bg3);
  border-top-color:var(--primary);
  border-radius:50%;
  animation:spin .9s linear infinite;
}
.waking-title{font-size:16px;font-weight:700;color:var(--text)}
.waking-sub{font-size:13px;color:var(--text-sub)}
@keyframes spin{to{transform:rotate(360deg)}}

/* ── 토스트 ── */
.toast-wrap{position:fixed;bottom:24px;right:24px;z-index:400;display:flex;flex-direction:column;gap:8px}
.toast{
  background:var(--bg2);
  border:1px solid var(--border);
  border-radius:10px;
  padding:13px 20px;font-size:14px;font-weight:500;
  animation:slideIn .2s ease;
  min-width:260px;line-height:1.5;
  color:var(--text);
  box-shadow:var(--shadow-md);
  letter-spacing:-.01em;
}
.toast-ok{border-left:3px solid var(--green)}
.toast-err{border-left:3px solid var(--red)}
.toast-info{border-left:3px solid var(--primary)}
@keyframes slideIn{from{transform:translateX(100%);opacity:0}to{transform:translateX(0);opacity:1}}

/* 반응형 */
@media(max-width:1024px){
  .active-grid,.skeleton-list{grid-template-columns:1fr}
  .feature-grid{grid-template-columns:repeat(2,1fr)}
  .hero-title{font-size:30px}
}
@media(max-width:640px){
  .home-inner{padding:40px 20px 32px}
  .feature-grid{grid-template-columns:1fr}
  .hero-title{font-size:26px}
  .hero-stats{flex-direction:column;gap:20px;padding:20px}
  .stat{border:none;padding:0;margin:0;flex-direction:row;align-items:baseline;gap:12px}
  .stat-num{font-size:28px}
  .gnb-inner{padding:0 10px;gap:8px}
  .logo-text,.user-name,.user-caret,.last-saved,.theme-btn{display:none}
  .gnb-nav{margin:0 auto}
  .gnb-item{padding:0 11px;font-size:13.5px;gap:5px}
  .gnb-item svg{display:none}
}
</style>
