<template>
  <div class="list-page">
    <div class="list-card">
      <!-- 헤더 -->
      <div class="list-header">
        <div class="search-wrap">
          <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
          <input v-model="search" class="search-input" placeholder="프로젝트명, 담당자로 검색..." />
          <button v-if="search" class="clear-btn" @click="search=''">✕</button>
        </div>
        <div class="header-right">
          <template v-if="isSelectMode">
            <span class="sel-count" v-if="selected.length > 0">{{ selected.length }}개 선택됨</span>
            <span class="sel-count" v-else>항목을 선택하세요</span>
            <button class="btn btn-danger-ghost btn-sm" v-if="selected.length > 0" @click="deleteSelected">선택 삭제</button>
            <button class="btn btn-ghost btn-sm" @click="cancelSelectMode">취소</button>
          </template>
          <template v-else>
            <span class="count-label">{{ sorted.length }}개 항목</span>
            <button v-if="editor" class="btn btn-ghost btn-sm" @click="isSelectMode=true">선택하기</button>
            <select v-model="sortKey" class="filter-select">
              <option value="latest">최신 등록순</option>
              <option value="oldest">오래된순</option>
              <option value="endDate">마감일 빠른순</option>
              <option value="name">이름순</option>
            </select>
            <select v-model="statusFilter" class="filter-select">
              <option value="">전체 상태</option>
              <option value="progress">진행중</option>
              <option value="risk">리스크</option>
              <option value="overdue">지연</option>
              <option value="done">완료</option>
              <option value="pending">대기</option>
            </select>
          </template>
        </div>
      </div>

      <!-- 컬럼 헤더 -->
      <div class="col-header">
        <div class="col-check" v-if="isSelectMode">
          <input type="checkbox" :checked="allSelected" @change="toggleAll" />
        </div>
        <span class="c-name" :style="{ marginLeft: isSelectMode ? '0' : '10px' }">프로젝트명</span>
        <span class="c-owner">등록자</span>
        <span class="c-people">작업자</span>
        <span style="width:90px;text-align:center">상태</span>
        <span style="width:140px;text-align:center">진행률</span>
        <span style="width:104px;text-align:center">마감일</span>
        <span style="width:104px;text-align:center">등록일</span>
        <span style="width:52px;text-align:center">태스크</span>
        <span style="width:50px"></span>
      </div>

      <!-- 로딩 스켈레톤 -->
      <!-- 처음 불러올 때만 스켈레톤 (삭제·수정 뒤 새로고침 땐 기존 목록 유지) -->
      <div v-if="loading && !projects.length" class="skeleton-wrap">
        <div v-for="i in 4" :key="i" class="skeleton-row">
          <div class="sk sk-name"></div>
          <div class="sk sk-sm"></div>
          <div class="sk sk-sm"></div>
          <div class="sk sk-md"></div>
          <div class="sk sk-sm"></div>
          <div class="sk sk-xs"></div>
        </div>
      </div>

      <div v-else-if="paged.length === 0" class="empty-state">
        <div>{{ search || statusFilter ? '검색 결과가 없습니다' : 'WBS 프로젝트가 없습니다' }}</div>
      </div>

      <div v-for="proj in (loading && !projects.length ? [] : paged)" :key="proj.id" class="proj-row"
        :class="{ selected: selected.includes(proj.id) }"
        @click="handleRowClick(proj, $event)">
        <!-- 체크박스 -->
        <div class="col-check" v-if="isSelectMode" @click.stop>
          <input type="checkbox" :value="proj.id" v-model="selected" />
        </div>
        <!-- 프로젝트명 -->
        <div class="proj-name-cell c-name" :style="{ marginLeft: isSelectMode ? '0' : '10px' }">
          <div class="proj-name">{{ proj.name }}</div>
          <div class="proj-desc">{{ proj.description || '설명 없음' }}</div>
        </div>
        <!-- 등록자 -->
        <div class="c-owner owner-cell">
          <template v-if="proj.pm"><avatar-stack :value="proj.pm" :size="22" show-name /></template>
          <span v-else class="people-empty">-</span>
        </div>
        <!-- 작업자 (태스크 담당자) -->
        <div class="c-people people-cell" :title="peopleOf(proj).join(', ')">
          <template v-if="peopleOf(proj).length">
            <avatar-stack :value="peopleOf(proj).join(',')" :max="3" :size="24" hide-more />
            <span class="people-names">{{ peopleText(peopleOf(proj)) }}</span>
          </template>
          <span v-else class="people-empty">작업자 없음</span>
        </div>
        <!-- 상태 -->
        <div style="width:90px;display:flex;justify-content:center">
          <span class="status-badge" :class="STATUS_CLASS[proj.status || 'pending']">
            {{ STATUS_LABEL[proj.status || 'pending'] }}
          </span>
        </div>
        <!-- 진행률 -->
        <div style="width:140px;display:flex;justify-content:center">
          <div class="prog-row">
            <div class="prog-wrap">
              <div class="prog-fill" :style="{ width:(proj.progress||0)+'%', background: progColor(proj.progress||0) }"></div>
            </div>
            <span class="prog-text">{{ proj.progress || 0 }}%</span>
          </div>
        </div>
        <!-- 마감일 -->
        <div class="proj-date" style="width:104px;text-align:center">{{ proj.endDate || '-' }}</div>
        <!-- 등록일 -->
        <div class="proj-date" style="width:104px;text-align:center">{{ fmtDate(proj.createdAt) }}</div>
        <!-- 태스크 수 -->
        <div class="proj-count" style="width:52px;text-align:center">{{ proj.total || 0 }}</div>
        <!-- 3dot -->
        <div class="action-cell" style="width:50px" @click.stop>
          <div class="menu-wrapper">
            <button class="icon-btn dot-btn" @click="toggleMenu(proj.id, $event)">
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="1"/><circle cx="12" cy="5" r="1"/><circle cx="12" cy="19" r="1"/></svg>
            </button>
            <div v-if="activeMenuId===proj.id" class="dropdown-menu">
              <button class="dropdown-item" @click="handleEdit(proj)">수정</button>
              <button v-if="canDelete(proj)" class="dropdown-item danger" @click="handleDelete(proj)">삭제</button>
            </div>
          </div>
        </div>
      </div>

      <!-- 페이지네이션 -->
      <div class="pagination" v-if="totalPages > 1">
        <span class="pg-info">{{ (page-1)*PAGE_SIZE+1 }}-{{ Math.min(page*PAGE_SIZE, sorted.length) }} / {{ sorted.length }}</span>
        <div class="pg-btns">
          <button class="pg-btn" :disabled="page===1" @click="page--">이전</button>
          <button v-for="n in totalPages" :key="n" class="pg-btn" :class="{on: page===n}" @click="page=n">{{ n }}</button>
          <button class="pg-btn" :disabled="page===totalPages" @click="page++">다음</button>
        </div>
      </div>
    </div>

    <!-- 커스텀 확인 모달 -->
    <confirm-modal
      :open="confirm.open"
      :title="confirm.title"
      :description="confirm.desc"
      :confirm-text="confirm.confirmText"
      :cancel-text="'취소'"
      :variant="confirm.variant"
      :loading="confirm.loading"
      @confirm="doConfirm"
      @cancel="cancelConfirm"
    />
  </div>
</template>

<script>
import { STATUS_LABEL, STATUS_CLASS } from '../utils.js'
import ConfirmModal from './ConfirmModal.vue'
import AvatarStack from './AvatarStack.vue'
import { api } from '../api/index.js'
import { splitPeople } from '../wbsKit.js'
import { canEdit, canDelete } from '../auth.js'

const PAGE_SIZE = 10

export default {
  name: 'WBSList',
  components: { ConfirmModal, AvatarStack },
  props: { projects: Array, loading: { type: Boolean, default: false } },
  emits: ['select', 'new', 'edit', 'delete'],
  data() {
    return {
      search: '', statusFilter: '', sortKey: 'latest',
      page: 1, PAGE_SIZE,
      STATUS_LABEL, STATUS_CLASS,
      activeMenuId: null,
      peopleMap: {},   // 서버가 작업자 목록을 안 보낼 때 직접 모은 값
      selected: [],
      isSelectMode: false,
      // 커스텀 확인 모달 상태
      confirm: {
        open: false,
        title: '',
        desc: '',
        confirmText: '확인',
        variant: 'default',
        loading: false,
        action: null,   // () => Promise<void>
      },
    }
  },
  computed: {
    editor() { return canEdit() },
    filtered() {
      const q = this.search.toLowerCase()
      return this.projects.filter(p => {
        const matchSearch = !q || p.name.toLowerCase().includes(q) || (p.pm||'').toLowerCase().includes(q) || this.peopleOf(p).some(n => n.toLowerCase().includes(q))
        const matchStatus = !this.statusFilter || p.status === this.statusFilter
        return matchSearch && matchStatus
      })
    },
    sorted() {
      const list = [...this.filtered]
      if (this.sortKey === 'latest')  list.sort((a,b) => (b.createdAt||'') > (a.createdAt||'') ? 1 : -1)
      if (this.sortKey === 'oldest')  list.sort((a,b) => (a.createdAt||'') > (b.createdAt||'') ? 1 : -1)
      if (this.sortKey === 'endDate') list.sort((a,b) => (a.endDate||'9999') > (b.endDate||'9999') ? 1 : -1)
      if (this.sortKey === 'name')    list.sort((a,b) => a.name.localeCompare(b.name))
      return list
    },
    totalPages() { return Math.ceil(this.sorted.length / PAGE_SIZE) || 1 },
    paged()      { const s=(this.page-1)*PAGE_SIZE; return this.sorted.slice(s, s+PAGE_SIZE) },
    allSelected(){ return this.paged.length > 0 && this.paged.every(p => this.selected.includes(p.id)) },
  },
  watch: {
    search()      { this.page = 1 },
    statusFilter(){ this.page = 1 },
    sortKey()     { this.page = 1 },
    projects: { immediate: true, handler: 'fillPeople' },
  },
  mounted()      { document.addEventListener('click', this.closeMenu) },
  beforeUnmount(){ document.removeEventListener('click', this.closeMenu) },
  methods: {
    canDelete,
    peopleOf(p) { return Array.isArray(p.assignees) ? p.assignees : (this.peopleMap[p.id] || []) },
    // 예전 서버(assignees 없음)일 때 프로젝트별 업무를 받아 작업자 이름을 모음
    async fillPeople(list) {
      const need = (list || []).filter(p => !Array.isArray(p.assignees) && (p.total || 0) > 0)
      await Promise.all(need.map(async p => {
        try {
          const tasks = await api.getTasks(p.id)
          const cnt = {}
          tasks.forEach(t => splitPeople(t.assignee).forEach(n => { cnt[n] = (cnt[n] || 0) + 1 }))
          this.peopleMap = { ...this.peopleMap, [p.id]: Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a] || a.localeCompare(b, 'ko')) }
        } catch (e) { /* 목록 표시만 못 할 뿐 */ }
      }))
    },
    peopleText(list) { return list.length > 4 ? list.slice(0, 4).join(', ') + ` 외 ${list.length - 4}명` : list.join(', ') },
    fmtDate(d) {
      if (!d) return '-'
      return String(d).slice(0, 10)
    },
    progColor(p) {
      if (p >= 100) return 'var(--green)'
      if (p >= 70)  return '#4ade80'
      if (p >= 40)  return 'var(--yellow)'
      if (p > 0)    return '#fb923c'
      return 'var(--muted)'
    },
    handleRowClick(proj, e) {
      if (this.isSelectMode || this.selected.length > 0) {
        const idx = this.selected.indexOf(proj.id)
        if (idx >= 0) this.selected.splice(idx, 1)
        else this.selected.push(proj.id)
      } else {
        this.$emit('select', proj)
      }
    },
    toggleAll(e) {
      if (e.target.checked) this.selected = this.paged.map(p => p.id)
      else this.selected = []
    },
    deleteSelected() {
      const n = this.selected.length
      this.openConfirm({
        title: `선택한 프로젝트 ${n}개 삭제`,
        desc: `선택한 <b>${n}개</b> 프로젝트가 삭제됩니다.<br>포함된 태스크도 모두 함께 삭제됩니다.`,
        confirmText: '삭제',
        variant: 'danger',
        action: () => {
          for (const id of [...this.selected]) {
            this.$emit('delete', id)
          }
          this.cancelSelectMode()
        },
      })
    },
    cancelSelectMode() {
      this.isSelectMode = false
      this.selected = []
    },
    toggleMenu(id, e) {
      this.activeMenuId = (this.activeMenuId === id) ? null : id
      if (this.activeMenuId) {
        this.$nextTick(() => {
          const menu = document.querySelector('.dropdown-menu')
          if (menu && e) {
            const rect = e.currentTarget.getBoundingClientRect()
            menu.style.top = (rect.bottom + 4) + 'px'
            menu.style.left = (rect.right - 88) + 'px'
          }
        })
      }
    },
    closeMenu(e) {
      // 메뉴 안을 누른 클릭이면 그대로 두고, 그 외(바깥 클릭·코드에서 호출)는 닫기
      if (e && e.target && e.target.closest && e.target.closest('.menu-wrapper')) return
      this.activeMenuId = null
    },
    handleEdit(proj)  { this.$emit('edit', proj); this.closeMenu() },
    handleDelete(proj){
      this.closeMenu()
      this.openConfirm({
        title: '프로젝트 삭제',
        desc: `<b>${this.escape(proj.name)}</b> 를 삭제하시겠습니까?<br>포함된 태스크도 모두 함께 삭제됩니다.`,
        confirmText: '삭제',
        variant: 'danger',
        action: () => this.$emit('delete', proj.id),
      })
    },
    // ─── 커스텀 확인 모달 헬퍼 ─────────────────────────────
    openConfirm({ title, desc, confirmText, variant='default', action }) {
      this.confirm.open        = true
      this.confirm.title       = title || '확인'
      this.confirm.desc        = desc || ''
      this.confirm.confirmText = confirmText || '확인'
      this.confirm.variant     = variant
      this.confirm.loading     = false
      this.confirm.action      = action
    },
    cancelConfirm() {
      this.confirm.open = false
      this.confirm.action = null
      this.confirm.loading = false
    },
    async doConfirm() {
      if (!this.confirm.action) { this.cancelConfirm(); return }
      try {
        this.confirm.loading = true
        await this.confirm.action()
      } catch(e) {
        console.error(e)
      } finally {
        this.cancelConfirm()
      }
    },
    escape(s) {
      return String(s || '').replace(/[&<>"']/g, m => ({
        '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
      }[m]))
    },
  }
}
</script>

<style scoped>
.list-page {
  padding: 28px 5%; width: 100%;
  font-family: 'Pretendard Variable', Pretendard, 'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif;
}

@media (max-width: 1024px) {
  .list-page { padding: 20px 24px }
}
.list-card { background: var(--bg2); border: 1px solid var(--border); border-radius: 14px; overflow: hidden; box-shadow: var(--shadow-sm) }

.list-header { display:flex; align-items:center; justify-content:space-between; gap:12px; padding:16px 14px; border-bottom:1px solid var(--border); flex-wrap:wrap }
.search-wrap { display:flex; align-items:center; gap:9px; background:var(--bg3); border:1px solid var(--border); border-radius:10px; padding:10px 14px; flex:1; min-width:220px; transition:border-color .15s }
.search-wrap:focus-within { border-color:var(--primary) }
.search-icon { width:16px; height:16px; color:var(--muted); flex-shrink:0 }
.search-input{ background:transparent; border:none; outline:none; color:var(--text); font-size:14px; width:100%; font-family:inherit; font-weight:500 }
.search-input::placeholder{ color:var(--muted) }
.clear-btn   { background:none; border:none; color:var(--muted); cursor:pointer; font-size:14px }
.header-right{ display:flex; align-items:center; gap:10px; flex-wrap:wrap }
.count-label { font-size:13px; color:var(--text-sub); font-weight:500 }
.sel-count   { font-size:13px; font-weight:700; color:var(--primary) }
.filter-select{ background:var(--bg2); border:1px solid var(--border2); border-radius:9px; padding:9px 14px; color:var(--text); font-size:13px; outline:none; cursor:pointer; font-family:inherit; font-weight:500 }

.col-check { width:40px; flex-shrink:0; display:flex; align-items:center; justify-content:center }
.col-check input { cursor:pointer; width:16px; height:16px; accent-color:var(--primary) }

.col-header { display:flex; align-items:center; padding:12px 14px; border-bottom:1px solid var(--border); background:var(--bg3) }
.col-header span { font-size:12px; color:var(--text-sub); font-weight:700; letter-spacing:.02em }

.proj-row { display:flex; align-items:center; padding:14px 14px; border-bottom:1px solid var(--border); cursor:pointer; transition:background .12s }
.proj-row:hover { background:var(--bg3) }
.proj-row.selected { background:var(--primary-dim) }
.proj-row:last-child { border-bottom:none }

.proj-name-cell { overflow:hidden }
.proj-name  { font-size:15px; font-weight:700; color:var(--text); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; letter-spacing:-.01em }
.proj-desc  { font-size:12px; color:var(--text-sub); margin-top:3px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; font-weight:500 }
.proj-pm, .proj-count { font-size:13px; color:var(--text-sub); font-weight:500 }
.proj-date { font-size:13px; color:var(--text-sub); font-weight:500; font-family:'JetBrains Mono', monospace; white-space:nowrap }
.c-name { flex: 0 0 300px; min-width: 0 }
.c-owner { flex: 0 0 130px; min-width: 0; padding-left: 16px }
.owner-cell { display:flex; align-items:center; overflow:hidden }
.c-people { flex: 1 1 auto; min-width: 0; padding: 0 16px }
.people-cell { display:flex; align-items:center; gap:8px; overflow:hidden }
.people-names { font-size:13.5px; color:var(--text); font-weight:500; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; min-width:0 }
.people-empty { font-size:13px; color:var(--muted) }
.status-badge { padding:4px 10px; border-radius:7px; font-size:12px; font-weight:700; letter-spacing:-.01em }
.sb-done    { background:var(--green-dim); color:var(--green) }
.sb-progress{ background:var(--primary-dim);  color:var(--primary) }
.sb-risk    { background:var(--yellow-dim);color:var(--yellow) }
.sb-overdue { background:var(--red-dim);   color:var(--red) }
.sb-pending { background:var(--bg4);     color:var(--muted) }

.prog-row  { display:flex; align-items:center; gap:8px }
.prog-wrap { width:72px; flex-shrink:0; height:5px; background:var(--bg4); border-radius:100px; overflow:hidden }
.prog-fill { height:100%; transition:width .3s }
.prog-text { font-size:12px; color:var(--text); font-weight:700; min-width:32px; text-align:right }

.action-cell  { text-align:center }
.menu-wrapper { position:relative; display:inline-block }
.dot-btn      { background:none; border:none; color:var(--muted); cursor:pointer; padding:6px; border-radius:6px; display:flex; align-items:center; opacity:0; transition:opacity .15s }
.proj-row:hover .dot-btn { opacity:1 }
.dot-btn:hover{ background:var(--bg4); color:var(--text) }
.dropdown-menu{ position:fixed; background:var(--bg2); border:1px solid var(--border2); border-radius:10px; padding:5px; z-index:999; min-width:100px; box-shadow:var(--shadow-lg); display:flex; flex-direction:column; gap:1px }
.dropdown-item{ width:100%; background:none; border:none; padding:9px 14px; text-align:left; color:var(--text); font-size:13px; cursor:pointer; border-radius:6px; font-family:inherit; font-weight:500 }
.dropdown-item:hover { background:var(--bg3) }
.dropdown-item.danger { color:var(--red) }

.btn { display:inline-flex; align-items:center; padding:9px 14px; border-radius:8px; font-size:13px; cursor:pointer; border:none; font-family:inherit; font-weight:600; transition:all .15s }
.btn-ghost { background:var(--bg2); color:var(--text-sub); border:1px solid var(--border2) }
.btn-ghost:hover{ background:var(--bg3); color:var(--text); border-color:var(--primary) }
.btn-danger-ghost { background:var(--bg2); color:var(--red); border:1px solid var(--red-dim) }
.btn-danger-ghost:hover{ background:var(--red-dim) }
.btn-sm { padding:8px 13px; font-size:12px }
.icon-btn{ background:none; border:none; cursor:pointer; display:flex; align-items:center }

.pagination { display:flex; align-items:center; justify-content:space-between; padding:12px 14px; border-top:1px solid var(--border) }
.pg-info { font-size:12px; color:var(--text-sub); font-weight:500 }
.pg-btns { display:flex; gap:4px }
.pg-btn  { padding:7px 12px; border-radius:7px; border:1px solid var(--border); background:var(--bg2); color:var(--text-sub); font-size:12px; cursor:pointer; font-family:inherit; font-weight:600; transition:all .12s }
.pg-btn:disabled { opacity:.3; cursor:default }
.pg-btn.on { background:var(--primary); color:#fff; border-color:var(--primary) }

.skeleton-wrap { padding:8px 0 }
.skeleton-row  { display:flex; align-items:center; gap:12px; padding:14px 14px; border-bottom:1px solid var(--border) }
.skeleton-row:last-child { border-bottom:none }
.sk { height:14px; border-radius:6px; background:linear-gradient(90deg, var(--bg3) 0%, var(--bg4) 50%, var(--bg3) 100%); background-size:200% 100%; animation:sk-shine 1.2s ease-in-out infinite }
.sk-name { flex:0 0 260px; height:18px } .sk-md { width:140px } .sk-sm { width:80px } .sk-xs { width:40px }
@keyframes sk-shine { 0% { background-position:200% 0 } 100% { background-position:-200% 0 } }

.empty-state { text-align:center; padding:80px 20px; color:var(--text-sub); font-size:14px; font-weight:500 }

</style>