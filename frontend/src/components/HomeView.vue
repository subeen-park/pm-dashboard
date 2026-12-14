<template>
  <div class="home">
    <div class="home-inner">
      <!-- 인사 -->
      <header class="h-head">
        <div>
          <div class="h-date">{{ todayLabel }}</div>
          <h1 class="h-title">{{ userName ? userName + '님, 안녕하세요' : '안녕하세요' }}</h1>
          <p class="h-desc">오늘 챙길 업무와 프로젝트 진행 상황이에요.</p>
        </div>
        <div class="h-actions">
          <button class="btn-soft" @click="$emit('go', 'calendar')">캘린더</button>
          <button class="btn-primary" @click="$emit('new')">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
            새 프로젝트
          </button>
        </div>
      </header>

      <!-- 숫자 -->
      <section class="stats">
        <button class="stat" @click="$emit('open-board', 'all')">
          <span class="st-label">진행 중 프로젝트</span>
          <span class="st-num">{{ loading ? '–' : activeProjects.length }}<em>개</em></span>
          <span class="st-sub">전체 {{ projects.length }}개 중</span>
        </button>
        <button class="stat" @click="$emit('open-board', 'all')">
          <span class="st-label">내 업무</span>
          <span class="st-num">{{ tasksLoading ? '–' : myOpen.length }}<em>건</em></span>
          <span class="st-sub">아직 끝나지 않은 업무</span>
        </button>
        <button class="stat" @click="$emit('open-board', 'all')">
          <span class="st-label">이번 주 마감</span>
          <span class="st-num" :class="{ warn: weekDue.length }">{{ tasksLoading ? '–' : weekDue.length }}<em>건</em></span>
          <span class="st-sub">7일 안에 끝나야 하는 업무</span>
        </button>
        <button class="stat" @click="$emit('open-board', 'all')">
          <span class="st-label">지연된 업무</span>
          <span class="st-num" :class="{ bad: overdue.length }">{{ tasksLoading ? '–' : overdue.length }}<em>건</em></span>
          <span class="st-sub">{{ overdue.length ? '마감일이 지났어요' : '지연 없이 잘 가고 있어요' }}</span>
        </button>
      </section>

      <div class="cols">
        <!-- 프로젝트 -->
        <section class="card">
          <div class="c-head">
            <h2>진행 중인 프로젝트</h2>
            <button class="link" @click="$emit('open-board', 'all')">WBS 보드에서 보기
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18l6-6-6-6"/></svg>
            </button>
          </div>

          <div v-if="loading && !projects.length" class="sk-list">
            <div v-for="n in 4" :key="n" class="sk-proj"><span class="sk w60"></span><span class="sk w90"></span></div>
          </div>
          <div v-else-if="!activeProjects.length" class="empty">
            진행 중인 프로젝트가 없어요.
            <button class="btn-soft" @click="$emit('new')">새 프로젝트 만들기</button>
          </div>
          <ul v-else class="proj-list">
            <li v-for="p in activeProjects.slice(0, 6)" :key="p.id" class="proj" @click="$emit('open-board', p.id)">
              <div class="pj-top">
                <span class="sdot" :class="'d-' + (p.status || 'pending')"></span>
                <span class="pj-name">{{ p.name }}</span>
                <span class="badge" :class="'b-' + (p.status || 'pending')">{{ STATUS_LABEL[p.status || 'pending'] }}</span>
              </div>
              <div class="pj-meta">
                <template v-if="p.pm"><span>등록자 {{ p.pm }}</span><span class="dot">·</span></template>
                <span :class="dueClass(p.endDate)">{{ dueText(p.endDate) }}</span>
                <span class="dot">·</span>
                <span>업무 {{ p.total || 0 }}건</span>
              </div>
              <div class="pj-prog">
                <span class="bar"><i :style="{ width: (p.progress || 0) + '%' }" :class="'f-' + (p.status || 'pending')"></i></span>
                <b>{{ p.progress || 0 }}%</b>
                <span class="pj-people"><avatar-stack v-if="peopleOf(p).length" :value="peopleOf(p).join(',')" :max="3" :size="24" /></span>
              </div>
            </li>
          </ul>
          <button v-if="activeProjects.length > 6" class="more" @click="$emit('open-board', 'all')">나머지 {{ activeProjects.length - 6 }}개 더 보기</button>
        </section>

        <!-- 내 업무 -->
        <section class="card">
          <div class="c-head">
            <h2>내 업무 <span class="cnt" v-if="myOpen.length">{{ myOpen.length }}</span></h2>
            <span class="c-sub">마감 빠른 순</span>
          </div>

          <div v-if="tasksLoading && !tasks.length" class="sk-list">
            <div v-for="n in 5" :key="n" class="sk-task"><span class="sk dot"></span><span class="sk w70"></span></div>
          </div>
          <div v-else-if="!myOpen.length" class="empty">
            지금 맡은 업무가 없어요.
            <span class="empty-sub">WBS 보드에서 담당자로 지정되면 여기에 보여요.</span>
          </div>
          <ul v-else class="task-list">
            <li v-for="t in myOpen.slice(0, 8)" :key="t.id" class="task" @click="$emit('open-board', t.projectId)">
              <span class="t-dot" :class="'d-' + statusOf(t)"></span>
              <div class="t-body">
                <div class="t-name">{{ t.task }}</div>
                <div class="t-proj">{{ projectName(t.projectId) }}<template v-if="t.group"> · {{ t.group }}</template></div>
              </div>
              <span class="t-due" :class="dueClass(t.endDate)">{{ shortDue(t.endDate) }}</span>
            </li>
          </ul>
          <button v-if="myOpen.length > 8" class="more" @click="$emit('open-board', 'all')">나머지 {{ myOpen.length - 8 }}건 더 보기</button>
        </section>
      </div>
    </div>
  </div>
</template>

<script>
import { api } from '../api/index.js'
import { STATUS_LABEL, getStatus } from '../utils.js'
import { splitPeople } from '../wbsKit.js'
import AvatarStack from './AvatarStack.vue'

const DAY = 86400000
const WD = ['일', '월', '화', '수', '목', '금', '토']
const URGENCY = { overdue: 0, risk: 1, progress: 2, pending: 3, hold: 4, done: 5 }
const pad = n => String(n).padStart(2, '0')
const todayKey = () => { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` }
const daysLeft = k => k ? Math.round((new Date(k + 'T00:00:00') - new Date(todayKey() + 'T00:00:00')) / DAY) : null

export default {
  name: 'HomeView',
  components: { AvatarStack },
  props: {
    projects: { type: Array, default: () => [] },
    loading: { type: Boolean, default: false },
    userName: { type: String, default: '' },
  },
  emits: ['open-board', 'new', 'go'],
  data() { return { STATUS_LABEL, tasks: [], tasksLoading: false } },
  computed: {
    todayLabel() { const d = new Date(); return `${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일 ${WD[d.getDay()]}요일` },
    activeProjects() {
      return this.projects.filter(p => p.status !== 'done')
        .sort((a, b) => (URGENCY[a.status || 'pending'] - URGENCY[b.status || 'pending']) || (a.endDate || '9999').localeCompare(b.endDate || '9999'))
    },
    openTasks() { return this.tasks.filter(t => { const s = getStatus(t); return s !== 'done' && s !== 'hold' }) },
    myOpen() {
      return this.openTasks.filter(t => splitPeople(t.assignee).includes(this.userName))
        .sort((a, b) => (a.endDate || '9999').localeCompare(b.endDate || '9999'))
    },
    weekDue() { return this.openTasks.filter(t => { const d = daysLeft(t.endDate); return d !== null && d >= 0 && d <= 7 }) },
    overdue() { return this.openTasks.filter(t => { const d = daysLeft(t.endDate); return d !== null && d < 0 }) },
    projectNames() { const m = {}; this.projects.forEach(p => { m[p.id] = p.name }); return m },
  },
  watch: {
    projects: { immediate: true, handler(list, old) {
      const ids = (list || []).map(p => p.id).join(','), oldIds = (old || []).map(p => p.id).join(',')
      if (ids !== oldIds) this.loadTasks()
    } },
  },
  methods: {
    async loadTasks() {
      if (!this.projects.length) { this.tasks = []; return }
      this.tasksLoading = true
      try { this.tasks = await api.getAllTasks() }
      catch (e) {
        const lists = await Promise.all(this.projects.map(p => api.getTasks(p.id).then(ts => ts.map(t => ({ ...t, projectId: p.id }))).catch(() => [])))
        this.tasks = lists.flat()
      } finally { this.tasksLoading = false }
    },
    statusOf(t) { return getStatus(t) },
    projectName(id) { return this.projectNames[id] || '' },
    peopleOf(p) { return (p.assignees || []).map(a => typeof a === 'string' ? a : a.name).filter(Boolean) },
    dueText(k) {
      const d = daysLeft(k)
      if (d === null) return '마감일 없음'
      const md = `${Number(k.slice(5, 7))}/${Number(k.slice(8, 10))} 마감`
      if (d < 0) return `${md} · ${-d}일 지남`
      if (d === 0) return `${md} · 오늘`
      return `${md} · ${d}일 남음`
    },
    shortDue(k) {
      const d = daysLeft(k)
      if (d === null) return '-'
      if (d < 0) return `${-d}일 지남`
      if (d === 0) return '오늘 마감'
      if (d === 1) return '내일 마감'
      return `D-${d}`
    },
    dueClass(k) { const d = daysLeft(k); return d === null ? '' : d < 0 ? 'c-bad' : d <= 3 ? 'c-warn' : '' },
  },
}
</script>

<style scoped>
.home {
  min-height: calc(100vh - 60px); padding: 26px 3% 48px; box-sizing: border-box;
  background: linear-gradient(180deg, color-mix(in srgb, var(--primary) 9%, var(--bg)) 0, var(--bg) 260px) no-repeat;
  --line: color-mix(in srgb, var(--text) 8%, transparent);
  --soft: color-mix(in srgb, var(--text) 4%, transparent);
  --card-shadow: 0 1px 2px rgba(15,23,42,.04), 0 10px 30px rgba(15,23,42,.06);
  --c-overdue: #f04452; --c-risk: #ff9f0a; --c-progress: #3182f6; --c-pending: #a0a7b1; --c-done: #2fb67b;
}
.home-inner { max-width: 1240px; margin: 0 auto; display: flex; flex-direction: column; gap: 20px }

.h-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; padding: 4px 4px 6px }
.h-date { font-size: 13.5px; font-weight: 600; color: var(--text-sub) }
.h-title { margin: 6px 0 6px; font-size: 28px; font-weight: 800; letter-spacing: -.03em; color: var(--text) }
.h-desc { margin: 0; font-size: 14.5px; color: var(--text-sub) }
.h-actions { display: flex; gap: 8px; flex-shrink: 0 }
.btn-primary, .btn-soft { display: inline-flex; align-items: center; justify-content: center; gap: 6px; height: 40px; padding: 0 16px; border: none; border-radius: 12px; font-size: 14px; font-weight: 700; cursor: pointer; font-family: inherit; white-space: nowrap }
.btn-primary { background: var(--c-progress); color: #fff }
.btn-primary:hover { filter: brightness(1.05) }
.btn-soft { background: var(--bg2); color: var(--text); box-shadow: 0 0 0 1px var(--line) }
.btn-soft:hover { background: var(--soft) }

.stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px }
.stat { display: flex; flex-direction: column; align-items: flex-start; gap: 6px; padding: 18px 20px; border: none; border-radius: 16px; background: var(--bg2); box-shadow: var(--card-shadow); cursor: pointer; font-family: inherit; text-align: left; transition: transform .15s }
.stat:hover { transform: translateY(-2px) }
.st-label { font-size: 13.5px; font-weight: 600; color: var(--text-sub) }
.st-num { font-size: 30px; font-weight: 800; letter-spacing: -.03em; color: var(--text); font-variant-numeric: tabular-nums; line-height: 1.15 }
.st-num em { font-style: normal; font-size: 15px; font-weight: 700; margin-left: 3px; color: var(--text-sub) }
.st-num.warn { color: var(--c-risk) }
.st-num.bad { color: var(--c-overdue) }
.st-sub { font-size: 12.5px; color: var(--muted) }

.cols { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); gap: 20px; align-items: start }
.card { background: var(--bg2); border-radius: 18px; box-shadow: var(--card-shadow); padding: 20px 20px 14px }
.c-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 10px; padding: 0 4px }
.c-head h2 { margin: 0; font-size: 17px; font-weight: 800; letter-spacing: -.02em; color: var(--text); display: flex; align-items: center; gap: 8px }
.cnt { min-width: 22px; height: 22px; padding: 0 7px; box-sizing: border-box; border-radius: 99px; background: var(--c-progress); color: #fff; font-size: 12px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center }
.c-sub { font-size: 12.5px; color: var(--muted) }
.link { display: inline-flex; align-items: center; gap: 3px; border: none; background: none; color: var(--c-progress); font-size: 13.5px; font-weight: 700; cursor: pointer; font-family: inherit; padding: 4px 6px; border-radius: 8px }
.link:hover { background: color-mix(in srgb, var(--c-progress) 9%, transparent) }

.proj-list, .task-list { list-style: none; margin: 0; padding: 0 }
.proj { padding: 14px 12px; border-radius: 12px; cursor: pointer; transition: background .12s }
.proj + .proj { border-top: 1px solid var(--line) }
.proj:hover { background: var(--soft) }
.proj:hover + .proj { border-top-color: transparent }
.pj-top { display: flex; align-items: center; gap: 9px }
.pj-name { flex: 1; min-width: 0; font-size: 15.5px; font-weight: 700; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.pj-meta { display: flex; flex-wrap: wrap; gap: 5px; margin: 5px 0 10px 17px; font-size: 13px; color: var(--text-sub) }
.pj-meta .dot { color: var(--muted) }
.pj-prog { display: flex; align-items: center; gap: 10px; margin-left: 17px }
.pj-prog .bar { flex: 1; height: 7px; border-radius: 99px; background: var(--line); overflow: hidden }
.pj-prog .bar i { display: block; height: 100%; border-radius: 99px; background: var(--c-progress) }
.pj-prog b { width: 40px; font-size: 13.5px; font-weight: 700; color: var(--text); text-align: right; font-variant-numeric: tabular-nums }
.pj-people { flex-shrink: 0; width: 96px; display: flex; justify-content: flex-end }
.f-overdue { background: var(--c-overdue) !important } .f-risk { background: var(--c-risk) !important } .f-done { background: var(--c-done) !important } .f-pending, .f-hold { background: var(--c-pending) !important }

.badge { padding: 3px 9px; border-radius: 99px; font-size: 12px; font-weight: 700; white-space: nowrap; background: color-mix(in srgb, var(--c-pending) 16%, transparent); color: color-mix(in srgb, var(--c-pending) 70%, var(--text)) }
.b-overdue { background: color-mix(in srgb, var(--c-overdue) 13%, transparent); color: var(--c-overdue) }
.b-risk { background: color-mix(in srgb, var(--c-risk) 16%, transparent); color: color-mix(in srgb, var(--c-risk) 80%, var(--text)) }
.b-progress { background: color-mix(in srgb, var(--c-progress) 12%, transparent); color: var(--c-progress) }
.b-done { background: color-mix(in srgb, var(--c-done) 14%, transparent); color: var(--c-done) }
.sdot, .t-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; background: var(--c-pending) }
.d-overdue { background: var(--c-overdue) } .d-risk { background: var(--c-risk) } .d-progress { background: var(--c-progress) } .d-done { background: var(--c-done) }
.c-bad { color: var(--c-overdue) !important; font-weight: 700 }
.c-warn { color: color-mix(in srgb, var(--c-risk) 85%, var(--text)) !important; font-weight: 700 }

.task { display: flex; align-items: center; gap: 12px; padding: 11px 12px; border-radius: 12px; cursor: pointer }
.task:hover { background: var(--soft) }
.t-body { flex: 1; min-width: 0 }
.t-name { font-size: 14.5px; font-weight: 600; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.t-proj { margin-top: 2px; font-size: 12.5px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.t-due { flex-shrink: 0; font-size: 13px; font-weight: 600; color: var(--text-sub); font-variant-numeric: tabular-nums }
.more { width: 100%; height: 38px; margin-top: 6px; border: none; border-radius: 10px; background: var(--soft); color: var(--text-sub); font-size: 13.5px; font-weight: 600; cursor: pointer; font-family: inherit }
.more:hover { color: var(--text) }

.empty { display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 40px 10px; font-size: 14px; color: var(--text-sub); text-align: center }
.empty-sub { font-size: 12.5px; color: var(--muted) }

.sk-list { display: flex; flex-direction: column; gap: 4px; padding: 4px 0 8px }
.sk-proj { display: flex; flex-direction: column; gap: 10px; padding: 16px 12px }
.sk-task { display: flex; align-items: center; gap: 12px; padding: 14px 12px }
.sk { display: block; height: 12px; border-radius: 99px; background: linear-gradient(90deg, var(--soft) 0%, color-mix(in srgb, var(--text) 8%, transparent) 50%, var(--soft) 100%); background-size: 200% 100%; animation: sk 1.2s ease-in-out infinite }
.sk.dot { width: 10px; height: 10px }
.w60 { width: 60% } .w90 { width: 90%; height: 7px } .w70 { width: 70% }
@keyframes sk { from { background-position: 200% 0 } to { background-position: -200% 0 } }

@media (max-width: 960px) {
  .cols { grid-template-columns: minmax(0, 1fr) }
  .stats { grid-template-columns: repeat(2, minmax(0, 1fr)) }
}
@media (max-width: 600px) {
  .home { padding: 18px 10px 32px }
  .h-head { flex-direction: column; align-items: flex-start }
  .h-title { font-size: 23px }
  .h-actions { width: 100% }
  .h-actions button { flex: 1 }
  .stats { gap: 10px }
  .stat { padding: 14px 16px }
  .st-num { font-size: 25px }
  .st-sub { display: none }
  .card { padding: 14px 10px 10px; border-radius: 16px }
  .pj-people { display: none }
}
</style>
