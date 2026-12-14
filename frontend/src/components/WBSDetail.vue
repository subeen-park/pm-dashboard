<template>
  <div class="wd-page">
    <!-- 프로젝트 헤더 -->
    <div class="pj-head">
      <div class="pj-inner">
        <div class="pj-top">
          <div class="pj-left">
            <button class="back-btn" @click="$emit('back')" aria-label="WBS 목록으로">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M15 18l-6-6 6-6"/></svg>
            </button>
            <div class="pj-icon">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 6h9M8 12h10M6 18h8"/></svg>
            </div>
            <div class="pj-text">
              <div class="pj-crumb">WBS 보드</div>
              <h1 class="pj-name">{{ project.name }}</h1>
            </div>
            <div class="pj-meta">
              <span v-if="project.pm" class="meta-item">등록자 <b>{{ project.pm }}</b></span>
              <span v-if="project.endDate" class="meta-item">마감 <b class="mono">{{ project.endDate }}</b></span>
              <span class="meta-item">진행률 <b>{{ overall }}%</b></span>
              <span v-if="cnt('overdue')" class="alert a-red" @click="activeTab = 'overview'">지연 {{ cnt('overdue') }}</span>
              <span v-if="cnt('risk')" class="alert a-yellow" @click="activeTab = 'overview'">마감 임박 {{ cnt('risk') }}</span>
            </div>
          </div>

          <div class="pj-actions">
            <div class="inner-search">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>
              <input v-model="taskSearch" placeholder="업무명, 담당자, 항목 검색" />
            </div>

            <div class="menu-wrap" ref="uploadWrap">
              <button class="btn btn-ghost" @click="toggleMenu('upload')" :disabled="isUploading">
                <span v-if="isUploading" class="spin"></span>
                {{ isUploading ? '업로드 중...' : '엑셀 업로드' }}
                <svg v-if="!isUploading" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
              </button>
              <div v-if="openMenu === 'upload'" class="pop-menu">
                <input type="file" ref="excelInput" style="display:none" accept=".xlsx,.xls,.csv" @change="onFileSelected" />
                <button class="pop-item" @click="$refs.excelInput.click(); openMenu = ''">엑셀 파일 올리기</button>
                <button class="pop-item" @click="showSheetsModal = true; openMenu = ''">Google Sheets 링크로 가져오기</button>
                <div class="pop-div"></div>
                <button class="pop-item" @click="downloadTemplate(); openMenu = ''">업로드 양식 받기</button>
                <button class="pop-item" @click="showHistory = true; loadSnapshots(); openMenu = ''">업로드 기록 / 원복</button>
              </div>
            </div>

            <div class="menu-wrap" ref="moreWrap">
              <button class="btn btn-ghost icon-only" @click="toggleMenu('more')" aria-label="더보기">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><circle cx="5" cy="12" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="19" cy="12" r="2"/></svg>
              </button>
              <div v-if="openMenu === 'more'" class="pop-menu">
                <button class="pop-item" @click="$emit('edit-project', project); openMenu = ''">프로젝트 정보 수정</button>
                <button class="pop-item" :disabled="!tasks.length" @click="showBulkModal = true; openMenu = ''">진행률 한번에 수정</button>
                <template v-if="editor">
                  <div class="pop-div"></div>
                  <button class="pop-item danger" :disabled="!tasks.length" @click="confirmDeleteAll(); openMenu = ''">업무 전체 삭제</button>
                </template>
              </div>
            </div>

            <button class="btn btn-primary" @click="openAdd">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
              업무 추가
            </button>
          </div>
        </div>

        <nav class="pj-tabs">
          <button v-for="t in shownTabs" :key="t.key" class="pj-tab" :class="{ on: activeTab === t.key }" @click="activeTab = t.key">
            {{ t.label }}
            <span v-if="t.key === 'board' && tasks.length" class="tab-cnt">{{ filteredTasks.length }}</span>
          </button>
        </nav>
      </div>
    </div>

    <div class="detail-body">
      <w-b-s-planner v-if="activeTab === 'wbs'" :tasks="filteredTasks" :loading="tasksLoading" :saving-ids="savingIds"
        @edit="openEdit" @delete="deleteTask" @status="changeStatus" />
      <w-b-s-board v-else-if="activeTab === 'board'" :tasks="filteredTasks" @edit="openEdit" />
      <w-b-s-workload v-else-if="activeTab === 'workload'" :tasks="filteredTasks" @edit="openEdit" />
      <w-b-s-overview v-else-if="activeTab === 'overview'" :tasks="tasks" @edit="openEdit" />
      <notif-panel v-else-if="activeTab === 'notif'" :tasks="tasks" :logs="logs"
        @toast="$emit('toast', $event)" @reload-logs="$emit('reload-logs')" />
    </div>

    <task-form v-model="showForm" :edit-task="editingTask" :project-id="project.id" :limited="formLimited"
      @save="saveTask" @delete="deleteTask" />

    <!-- 커스텀 확인 모달 (전체 삭제 / 원복 등) -->
    <confirm-modal
      :open="confirmBox.open"
      :title="confirmBox.title"
      :description="confirmBox.desc"
      :confirm-text="confirmBox.confirmText"
      :variant="confirmBox.variant"
      :loading="confirmBox.loading"
      @confirm="doConfirmBox"
      @cancel="cancelConfirmBox"
    />

    <!-- 진행률 일괄 수정 모달 -->
    <div v-if="showBulkModal" class="overlay" @click.self="showBulkModal=false">
      <div class="modal modal-wide">
        <div class="modal-title">진행률 한번에 수정</div>
        <p class="modal-desc">태스크별 진행률을 한번에 수정할 수 있어요.</p>
        <div class="bulk-list">
          <div v-for="t in bulkTasks" :key="t.id" class="bulk-row">
            <div class="bulk-info">
              <span class="bulk-group" :style="groupBadgeStyle(t.group)">{{ t.group }}</span>
              <span class="bulk-name">{{ t.task }}</span>
            </div>
            <div class="bulk-control">
              <input type="range" min="0" max="100" step="5" v-model.number="t.progress" class="bulk-slider" :disabled="!canChangeStatus(t)" :title="canChangeStatus(t) ? '' : lockMsg" />
              <span class="bulk-val">{{ t.progress }}%</span>
              <select v-model.number="t.progress" class="bulk-select" :disabled="!canChangeStatus(t)">
                <option v-for="p in [0,10,20,30,40,50,60,70,80,90,100]" :key="p" :value="p">{{ p }}%</option>
              </select>
            </div>
          </div>
        </div>
        <div class="modal-actions">
          <button class="btn btn-ghost" @click="showBulkModal=false">취소</button>
          <button class="btn btn-primary" @click="saveBulkProgress" :disabled="isSavingBulk">
            {{ isSavingBulk ? '저장 중...' : '저장하기' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 업로드 확인 모달 -->
    <div v-if="showUploadConfirm" class="overlay">
      <div class="modal">
                <div class="modal-title">기존 태스크를 삭제하고 업로드할까요?</div>
        <p class="modal-desc">
          현재 <b>{{ tasks.length }}개</b>의 태스크가 등록되어 있습니다.<br>
          업로드 시 기존 데이터는 <b>자동 백업</b>되고, 새 데이터로 교체됩니다.<br>
          업로드 기록에서 언제든 원복할 수 있어요.
        </p>
        <div class="modal-actions">
          <button class="btn btn-ghost" @click="cancelUpload">취소</button>
          <button class="btn btn-danger" @click="confirmUpload">교체하기</button>
        </div>
      </div>
    </div>

    <!-- Google Sheets 모달 -->
    <div v-if="showSheetsModal" class="overlay" @click.self="showSheetsModal=false">
      <div class="modal">
        <div class="modal-title">Google Sheets 링크로 업로드</div>
        <p class="modal-desc">Google Sheets를 <b>링크가 있는 모든 사용자 — 뷰어</b> 공유 설정 후 URL을 붙여넣으세요.</p>
        <div class="field">
          <label>Google Sheets URL</label>
          <input v-model="sheetsUrl" placeholder="https://docs.google.com/spreadsheets/d/..." />
        </div>
        <div class="modal-actions">
          <button class="btn btn-ghost" @click="showSheetsModal=false">취소</button>
          <button class="btn btn-primary" @click="onSheetsConfirmRequest" :disabled="isUploading">확인</button>
        </div>
      </div>
    </div>

    <!-- 히스토리 / 원복 모달 -->
    <div v-if="showHistory" class="overlay" @click.self="showHistory=false">
      <div class="modal modal-wide">
        <div class="modal-title">업로드 기록 / 원복</div>
        <p class="modal-desc">업로드 전 자동 저장된 백업 목록이에요. 원하는 시점으로 원복할 수 있어요.</p>
        <div v-if="snapshots.length === 0" class="empty-state">저장된 백업이 없습니다</div>
        <div v-else class="snapshot-list">
          <div v-for="s in snapshots" :key="s.id" class="snapshot-row">
            <div class="snapshot-info">
              <div class="snapshot-label">{{ s.label }}</div>
              <div class="snapshot-time">{{ s.created_at }}</div>
            </div>
            <button class="btn btn-ghost btn-sm" @click="restoreSnapshot(s)" :disabled="isRestoring">
              {{ isRestoring && restoringId===s.id ? '복원 중...' : '이 시점으로 원복' }}
            </button>
          </div>
        </div>
        <div class="modal-actions">
          <button class="btn btn-ghost" @click="showHistory=false">닫기</button>
        </div>
      </div>
    </div>
  </div>
</template>
<script>
import { api } from '../api/index.js'
import { getStatus, statusPatch } from '../utils.js'
import { canEdit, canEditTask, canChangeStatus, PROGRESS_LOCK_MSG } from '../auth.js'
import WBSPlanner   from './WBSPlanner.vue'
import WBSBoard     from './WBSBoard.vue'
import WBSWorkload  from './WBSWorkload.vue'
import WBSOverview  from './WBSOverview.vue'
import NotifPanel   from './NotifPanel.vue'
import TaskForm     from './TaskForm.vue'
import ConfirmModal from './ConfirmModal.vue'

const TABS = [
  { key:'wbs',      label:'WBS · 간트' },
  { key:'board',    label:'보드' },
  { key:'workload', label:'담당자별' },
  { key:'overview', label:'개요' },
  { key:'notif',    label:'알림 설정' },
]

export default {
  name: 'WBSDetail',
  components: { WBSPlanner, WBSBoard, WBSWorkload, WBSOverview, NotifPanel, TaskForm, ConfirmModal },
  props: { project: Object, logs: Array },
  emits: ['back', 'edit-project', 'toast', 'reload-logs', 'refresh-projects'],
  data() {
    return {
      confirmBox: { open:false, title:'', desc:'', confirmText:'확인', variant:'default', loading:false, action:null },
      lockMsg: PROGRESS_LOCK_MSG, tasks: [], activeTab: 'wbs', savingIds: [], formLimited: false, showForm: false, openMenu: '',
      editingTask: null, taskSearch: '', TABS,
      isUploading: false, showUploadMenu: false,
      showSheetsModal: false, sheetsUrl: '',
      focusOverdueAt: 0, tasksLoading: true,
      navStatus: '', navClosed: true,
      focusStatusAt: { status: '', ts: 0 },
      showBulkModal: false, bulkTasks: [], isSavingBulk: false,
      showUploadConfirm: false,
      pendingFile: null, pendingSheetsUrl: null,
      showHistory: false, snapshots: [],
      isRestoring: false, restoringId: null,
    }
  },
  async mounted() {
    await this.loadTasks()
    document.addEventListener('click', this.closeMenus)
  },
  beforeUnmount() { document.removeEventListener('click', this.closeMenus) },
  watch: {
    project() { this.loadTasks() },
    showBulkModal(v) {
      if (v) this.bulkTasks = this.tasks.map(t => ({ ...t }))
    },
  },
  computed: {
    editor() { return canEdit() },
    shownTabs() { return TABS },
    overall() {
      if (!this.tasks.length) return 0
      return Math.round(this.tasks.reduce((a, t) => a + (t.progress || 0), 0) / this.tasks.length)
    },
        navLabel() { return { progress:'진행중', risk:'리스크', overdue:'지연' }[this.navStatus] || '' },
    navCount() {
      if (this.navStatus === 'overdue')  return this.cnt('overdue')
      if (this.navStatus === 'risk')     return this.cnt('risk')
      if (this.navStatus === 'progress') return this.cnt('progress') + this.cnt('done')
      return 0
    },
    filteredTasks() {
      const q = (this.taskSearch || '').toLowerCase().trim()
      if (!q) return this.tasks
      return this.tasks.filter(t =>
        (t.task || '').toLowerCase().includes(q) ||
        (t.assignee || '').toLowerCase().includes(q) ||
        (t.group || '').toLowerCase().includes(q)
      )
    },
  },
  methods: {
    canChangeStatus,
    async loadTasks() {
      this.tasksLoading = true
      this.tasks = await api.getTasks(this.project.id)
      this.tasksLoading = false
    },
    cnt(s) { return this.tasks.filter(t => getStatus(t) === s).length },
    openAdd()      { this.formLimited = false; this.editingTask = null; this.showForm = true },
    openEdit(task) {
      // 팀원은 내가 담당인 업무만 (진행률·상태만 바꾸는 창)
      // 수정은 누구나. 진행률·상태는 업무 창 안에서 권한에 따라 잠김
      this.formLimited = false
      this.editingTask = {...task}; this.showForm = true
    },

    focusStatus(status) {
      const hasItems = status === 'overdue' ? this.cnt('overdue') :
                       status === 'risk'    ? this.cnt('risk') :
                       this.cnt('progress') + this.cnt('done')
      if (!hasItems) return
      if (this.activeTab !== 'wbs') this.activeTab = 'wbs'
      this.navStatus = status
      this.navClosed = false
      this.$nextTick(() => { this.focusStatusAt = { status, ts: Date.now() } })
    },
    focusOverdue() { this.focusStatus('overdue') },

    toggleMenu(name) { this.openMenu = this.openMenu === name ? '' : name },
    closeMenus(e) {
      const inside = [this.$refs.uploadWrap, this.$refs.moreWrap].some(el => el && el.contains(e.target))
      if (!inside) this.openMenu = ''
    },

    onFileSelected(event) {
      var file = event.target.files[0]
      if (!file) return
      if (this.tasks.length > 0) {
        this.pendingFile = file
        this.showUploadConfirm = true
      } else {
        this.doFileUpload(file)
      }
      event.target.value = ''
    },

    onSheetsConfirmRequest() {
      if (!this.sheetsUrl.trim()) { this.$emit('toast', {msg:'URL을 입력하세요', type:'err'}); return }
      if (this.tasks.length > 0) {
        this.pendingSheetsUrl = this.sheetsUrl
        this.showSheetsModal = false
        this.showUploadConfirm = true
      } else {
        this.showSheetsModal = false
        this.doSheetsUpload(this.sheetsUrl)
      }
    },

    confirmUpload() {
      this.showUploadConfirm = false
      if (this.pendingFile) {
        this.doFileUpload(this.pendingFile)
        this.pendingFile = null
      } else if (this.pendingSheetsUrl) {
        this.doSheetsUpload(this.pendingSheetsUrl)
        this.pendingSheetsUrl = null
      }
    },
    cancelUpload() {
      this.showUploadConfirm = false
      this.pendingFile = null
      this.pendingSheetsUrl = null
    },

    async doFileUpload(file) {
      this.isUploading = true
      try {
        var res = await api.uploadExcel(this.project.id, file)
        this.$emit('toast', {msg: res.count + '개 태스크 등록 완료', type:'ok'})
        await this.loadTasks(); this.$emit('refresh-projects')
      } catch(e) {
        this.$emit('toast', {msg: '업로드 실패: ' + e.message, type:'err'})
      } finally { this.isUploading = false }
    },

    async doSheetsUpload(url) {
      var csvUrl = this.sheetsToCsvUrl(url)
      if (!csvUrl) { this.$emit('toast', {msg:'올바른 Google Sheets URL이 아닙니다', type:'err'}); return }
      this.isUploading = true
      try {
        var res = await api.uploadSheetsUrl(this.project.id, csvUrl)
        this.$emit('toast', {msg: res.count + '개 태스크 등록 완료', type:'ok'})
        this.sheetsUrl = ''
        await this.loadTasks(); this.$emit('refresh-projects')
      } catch(e) {
        this.$emit('toast', {msg: '가져오기 실패: ' + e.message, type:'err'})
      } finally { this.isUploading = false }
    },

    sheetsToCsvUrl(url) {
      var match = url.match(/spreadsheets\/d\/([a-zA-Z0-9-_]+)/)
      if (!match) return null
      var id = match[1]
      var gidMatch = url.match(/gid=(\d+)/)
      var gid = gidMatch ? gidMatch[1] : '0'
      return 'https://docs.google.com/spreadsheets/d/' + id + '/export?format=csv&gid=' + gid
    },

    downloadTemplate() {
      var headers = ['WBS', '항목', '파트', '업무명', '담당자', '등급', '시작일', '종료일', '진행률', '상태', '메모']
      var sample = [
        ['1.0', '설계', '기구', '사양 검토 및 Concept Design',   '김PM',   '특급', '2026-04-06', '2026-04-10', '100', '완료',   ''],
        ['1.1', '설계', '기구', 'Schematic Design',                '김PM',   '고급', '2026-04-11', '2026-04-20', '100', '완료',   ''],
        ['1.2', '설계', '기구', 'Loader·Unloader 설계',           '이수연', '고급', '2026-04-21', '2026-05-10', '85',  '진행중', '납기 임박'],
        ['2.0', '구매', '전장', 'PC·모션카드·UPS 발주',            '박수빈', '중급', '2026-05-01', '2026-06-01', '40',  '진행중', ''],
        ['3.0', '조립', '기구', 'Loader·Unloader 조립',            '김기술', '고급', '2026-06-01', '2026-06-20', '0',   '대기',   ''],
      ]
      var rows = [headers].concat(sample).map(function(row) {
        return row.map(function(v) { return '"' + String(v).replace(/"/g, '""') + '"' }).join(',')
      })
      var csv = '\uFEFF' + rows.join('\r\n')
      var blob = new Blob([csv], {type:'text/csv;charset=utf-8;'})
      var url = URL.createObjectURL(blob)
      var a = document.createElement('a')
      a.href = url; a.download = 'wbs_upload_template.csv'
      document.body.appendChild(a); a.click()
      document.body.removeChild(a); URL.revokeObjectURL(url)
    },

    async saveBulkProgress() {
      this.isSavingBulk = true
      try {
        for (var i = 0; i < this.bulkTasks.length; i++) {
          var t = this.bulkTasks[i]
          var orig = this.tasks.find(function(o) { return o.id === t.id })
          if (orig && orig.progress !== t.progress && canChangeStatus(orig)) {
            await api.updateTask(this.project.id, t.id, Object.assign({}, orig, { progress: t.progress }))
          }
        }
        this.$emit('toast', { msg: '진행률이 저장되었습니다', type: 'ok' })
        this.showBulkModal = false
        await this.loadTasks(); this.$emit('refresh-projects')
      } catch(e) {
        this.$emit('toast', { msg: '저장 실패: ' + e.message, type: 'err' })
      } finally { this.isSavingBulk = false }
    },

    groupBadgeStyle(group) {
      var palettes = {
        '기획': { bg:'#dbeafe', color:'#1e40af' }, '기획팀': { bg:'#dbeafe', color:'#1e40af' },
        '디자인': { bg:'#ede9fe', color:'#5b21b6' }, '디자인팀': { bg:'#ede9fe', color:'#5b21b6' },
        '개발(BE)': { bg:'#dcfce7', color:'#166534' }, '개발(FE)': { bg:'#fef9c3', color:'#854d0e' },
        'QA': { bg:'#fce7f3', color:'#9d174d' }, 'QA팀': { bg:'#fce7f3', color:'#9d174d' },
      }
      var p = palettes[group] || { bg:'#f1f5f9', color:'#475569' }
      return { background: p.bg, color: p.color }
    },

    async moveTaskGroup(payload) {
      var task = payload.task, newGroup = payload.newGroup
      try {
        await api.updateTask(this.project.id, task.id, Object.assign({}, task, { group: newGroup }))
        await this.loadTasks()
        this.$emit('toast', { msg: task.task + ' → ' + newGroup + ' 이동 완료', type: 'ok' })
      } catch(e) {
        this.$emit('toast', { msg: '이동 실패: ' + e.message, type: 'err' })
      }
    },

    confirmDeleteAll() {
      const n = this.tasks.length
      this.openConfirmBox({
        title: '전체 태스크 삭제',
        desc: `이 프로젝트에 등록된 <b>${n}개</b> 태스크가 모두 삭제됩니다.<br>백업 스냅샷은 자동 저장되어 원복 가능합니다.`,
        confirmText: '전체 삭제',
        variant: 'danger',
        action: async () => {
          try {
            await api.saveSnapshotBeforeDelete(this.project.id)
            for (var i = 0; i < this.tasks.length; i++) {
              await api.deleteTask(this.project.id, this.tasks[i].id)
            }
            this.$emit('toast', { msg: '전체 태스크가 삭제되었습니다', type: 'info' })
            await this.loadTasks(); this.$emit('refresh-projects')
          } catch(e) {
            this.$emit('toast', { msg: '삭제 실패: ' + e.message, type: 'err' })
          }
        },
      })
    },

    async loadSnapshots() {
      try { this.snapshots = await api.getSnapshots(this.project.id) }
      catch(e) { this.snapshots = [] }
    },

    restoreSnapshot(s) {
      this.openConfirmBox({
        title: '이 시점으로 원복',
        desc: `<b>${this.escapeStr(s.label)}</b><br>이 시점으로 원복하시겠습니까?<br>현재 태스크는 자동으로 백업됩니다.`,
        confirmText: '원복',
        variant: 'warn',
        action: () => this._doRestore(s),
      })
    },
    async _doRestore(s) {
      this.isRestoring = true; this.restoringId = s.id
      try {
        var res = await api.restoreSnapshot(this.project.id, s.id)
        this.$emit('toast', {msg: res.count + '개 태스크로 원복 완료', type:'ok'})
        await this.loadTasks(); this.$emit('refresh-projects')
        await this.loadSnapshots()
      } catch(e) {
        this.$emit('toast', {msg: '원복 실패: ' + e.message, type:'err'})
      } finally { this.isRestoring = false; this.restoringId = null }
    },

    async saveTask(form) {
      try {
        if (form.id) await api.updateTask(this.project.id, form.id, form)
        else         await api.createTask(this.project.id, form)
      } catch (e) {
        this.showForm = false
        this.$emit('toast', { msg: '저장 실패: ' + e.message, type: 'err' })
        return
      }
      this.showForm = false
      await this.loadTasks(); this.$emit('refresh-projects')
      this.$emit('toast', {msg: form.id ? '업무가 수정되었습니다' : '업무가 추가되었습니다', type:'ok'})
    },
    // 표에서 상태 바로 바꾸기 — 화면 먼저 바꾸고 저장, 실패하면 되돌림
    async changeStatus({ task, label }) {
      if (!canChangeStatus(task)) { this.$emit('toast', { msg: '업무를 추가한 사람이나 관리자·PM만 바꿀 수 있어요', type: 'info' }); return }
      const idx = this.tasks.findIndex(t => t.id === task.id)
      if (idx < 0 || this.savingIds.includes(task.id)) return
      const before = { ...this.tasks[idx] }
      const next = { ...before, ...statusPatch(before, label) }
      this.tasks.splice(idx, 1, next)
      this.savingIds = [...this.savingIds, task.id]
      try {
        await api.updateTask(this.project.id, task.id, next)
        this.$emit('toast', { msg: `'${before.task}' → ${label}`, type: 'ok' })
        this.$emit('refresh-projects')
      } catch (e) {
        const i = this.tasks.findIndex(t => t.id === task.id)
        if (i >= 0) this.tasks.splice(i, 1, before)
        this.$emit('toast', { msg: '상태 저장 실패: ' + e.message, type: 'err' })
      } finally {
        this.savingIds = this.savingIds.filter(id => id !== task.id)
      }
    },
    async deleteTask(tid) {
      await api.deleteTask(this.project.id, tid)
      this.showForm = false
      await this.loadTasks(); this.$emit('refresh-projects')
      this.$emit('toast', {msg:'삭제되었습니다', type:'info'})
    },

    // ─── 커스텀 확인 모달 헬퍼 ─────────────────────────────
    openConfirmBox({ title, desc, confirmText, variant='default', action }) {
      this.confirmBox.open        = true
      this.confirmBox.title       = title || '확인'
      this.confirmBox.desc        = desc || ''
      this.confirmBox.confirmText = confirmText || '확인'
      this.confirmBox.variant     = variant
      this.confirmBox.loading     = false
      this.confirmBox.action      = action
    },
    cancelConfirmBox() {
      this.confirmBox.open = false
      this.confirmBox.action = null
      this.confirmBox.loading = false
    },
    async doConfirmBox() {
      if (!this.confirmBox.action) { this.cancelConfirmBox(); return }
      try {
        this.confirmBox.loading = true
        await this.confirmBox.action()
      } finally {
        this.cancelConfirmBox()
      }
    },
    escapeStr(s) {
      return String(s || '').replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]))
    },
  }
}
</script>

<style scoped>
.wd-page { min-height: calc(100vh - 56px); background: var(--bg) }

/* 프로젝트 헤더 */
.pj-head { background: var(--bg2); border-bottom: 1px solid var(--border) }
.pj-inner { padding: 18px 5% 0 }
.pj-top { display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 14px }
.pj-left { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; min-width: 0 }
.back-btn { width: 34px; height: 34px; border-radius: 9px; border: 1px solid var(--border2); background: var(--bg2); color: var(--text-sub); cursor: pointer; display: flex; align-items: center; justify-content: center }
.back-btn:hover { background: var(--bg3); color: var(--text) }
.pj-icon { width: 38px; height: 38px; border-radius: 10px; background: var(--primary-dim); color: var(--primary); display: flex; align-items: center; justify-content: center; flex-shrink: 0 }
.pj-crumb { font-size: 12px; color: var(--muted); font-weight: 600; margin-bottom: 1px }
.pj-name { font-size: 20px; font-weight: 800; color: var(--text); letter-spacing: -.02em; margin: 0; line-height: 1.3 }
.pj-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-left: 8px }
.meta-item { font-size: 13px; color: var(--muted); padding: 4px 10px; background: var(--bg3); border-radius: 7px }
.meta-item b { color: var(--text); font-weight: 700; margin-left: 3px }
.alert { font-size: 12.5px; font-weight: 700; padding: 4px 10px; border-radius: 7px; cursor: pointer }
.a-red { background: var(--red-dim); color: var(--red) }
.a-yellow { background: var(--yellow-dim); color: var(--yellow) }
.mono { font-family: 'JetBrains Mono', monospace }
.pj-actions { display: flex; align-items: center; gap: 8px }
.inner-search { display: flex; align-items: center; gap: 8px; background: var(--bg3); border: 1px solid transparent; border-radius: 9px; padding: 8px 12px; color: var(--muted) }
.inner-search:focus-within { border-color: var(--primary); background: var(--bg2) }
.inner-search input { background: transparent; border: none; outline: none; color: var(--text); font-size: 13.5px; width: 190px; font-family: inherit; font-weight: 500 }
.inner-search input::placeholder { color: var(--muted) }

.pj-tabs { display: flex; gap: 4px; overflow-x: auto; overflow-y: hidden; scrollbar-width: none }
.pj-tabs::-webkit-scrollbar { display: none }
.pj-tab {
  position: relative; padding: 10px 14px 12px; border: none; background: transparent; cursor: pointer;
  font-size: 14px; font-weight: 600; color: var(--text-sub); font-family: inherit; white-space: nowrap;
}
.pj-tab:hover { color: var(--text) }
.pj-tab.on { color: var(--primary); font-weight: 800 }
.pj-tab.on::after { content: ''; position: absolute; left: 10px; right: 10px; bottom: 0; height: 3px; border-radius: 3px 3px 0 0; background: var(--primary) }
.tab-cnt { margin-left: 4px; font-size: 12px; color: var(--muted); font-weight: 600 }

.detail-body { padding: 18px 5% 32px }

.menu-wrap { position: relative }
.pop-menu { position: absolute; right: 0; top: calc(100% + 6px); background: var(--bg2); border: 1px solid var(--border2); border-radius: 10px; padding: 5px; z-index: 200; min-width: 210px; box-shadow: var(--shadow-lg); display: flex; flex-direction: column; gap: 1px }
.pop-item { background: none; border: none; padding: 9px 12px; text-align: left; color: var(--text); font-size: 13.5px; cursor: pointer; border-radius: 7px; font-family: inherit; font-weight: 500 }
.pop-item:hover:not(:disabled) { background: var(--bg3) }
.pop-item:disabled { opacity: .4; cursor: not-allowed }
.pop-item.danger { color: var(--red) }
.pop-div { height: 1px; background: var(--border); margin: 4px 0 }
.icon-only { padding: 8px 10px !important }
.spin { width: 12px; height: 12px; border: 2px solid var(--border2); border-top-color: var(--primary); border-radius: 50%; animation: wdspin .7s linear infinite; display: inline-block }
@keyframes wdspin { to { transform: rotate(360deg) } }

.btn        { display:inline-flex; align-items:center; gap:6px; padding:8px 14px; border-radius:9px; font-size:13.5px; font-family:inherit; cursor:pointer; border:none; font-weight:600; transition:all .15s }
.btn-primary{ background:var(--primary); color:#fff }.btn-primary:hover{ background:var(--primary-hover) }
.btn-ghost  { background:var(--bg2); color:var(--text-sub); border:1px solid var(--border2) }.btn-ghost:hover{ background:var(--bg3); color:var(--text); border-color:var(--primary) }
.btn-danger { background:var(--red); color:#fff }.btn-danger:hover{ opacity:.9 }
.btn-danger-ghost { background:var(--bg2); color:var(--red); border:1px solid var(--red-dim) }.btn-danger-ghost:hover{ background:var(--red-dim) }
.btn-sm     { padding:7px 12px; font-size:12px }
.btn:disabled{ opacity:.5; cursor:not-allowed }


.overlay { position:fixed; inset:0; background:rgba(0,0,0,.5); z-index:300; display:flex; align-items:center; justify-content:center }
.modal   { background:var(--bg2); border:1px solid var(--border2); border-radius:12px; padding:28px; width:440px; max-width:90vw }
.modal-wide { width:560px }
.modal-icon  { font-size:32px; margin-bottom:12px }
.modal-title { font-size:15px; font-weight:600; margin-bottom:8px }
.modal-desc  { font-size:13px; color:var(--muted); margin-bottom:16px; line-height:1.7 }
.field       { margin-bottom:12px }
.field label { display:block; font-size:11px; color:var(--muted); margin-bottom:4px }
.field input { width:100%; background:var(--bg3); border:1px solid var(--border2); border-radius:6px; padding:8px 10px; color:var(--text); font-size:13px; font-family:inherit; outline:none }
.field input:focus { border-color:var(--amber) }
.modal-actions { display:flex; justify-content:flex-end; gap:8px; margin-top:20px }

.snapshot-list { display:flex; flex-direction:column; gap:6px; max-height:300px; overflow-y:auto; margin-bottom:8px }
.snapshot-row  { display:flex; align-items:center; justify-content:space-between; background:var(--bg3); border:1px solid var(--border); border-radius:8px; padding:10px 14px; gap:12px }
.snapshot-info { flex:1 }
.snapshot-label{ font-size:13px; font-weight:500; color:var(--text) }
.snapshot-time { font-size:11px; color:var(--muted); margin-top:2px }
.empty-state { text-align:center; padding:24px; color:var(--muted); font-size:13px }

/* 일괄 수정 */
.bulk-list  { display:flex; flex-direction:column; gap:6px; max-height:400px; overflow-y:auto; margin-bottom:12px }
.bulk-row   { display:flex; align-items:center; justify-content:space-between; gap:12px; padding:8px 10px; background:var(--bg3); border-radius:8px }
.bulk-info  { display:flex; align-items:center; gap:8px; flex:1; min-width:0 }
.bulk-group { padding:2px 6px; border-radius:4px; font-size:10px; font-weight:600; white-space:nowrap; flex-shrink:0 }
.bulk-name  { font-size:13px; color:var(--text); overflow:hidden; text-overflow:ellipsis; white-space:nowrap }
.bulk-control { display:flex; align-items:center; gap:8px; flex-shrink:0 }
.bulk-slider{ width:100px; accent-color:var(--amber) }
.bulk-val   { font-size:12px; font-family:'DM Mono',monospace; color:var(--text); width:36px; text-align:right }
.bulk-select{ background:var(--bg2); border:1px solid var(--border2); border-radius:5px; padding:3px 6px; color:var(--text); font-size:12px; outline:none }

/* 스티키 상태 네비게이터 */
.status-nav { position:sticky; bottom:16px; z-index:100; display:flex; justify-content:center; margin-top:12px; pointer-events:none }
.status-nav-inner { display:flex; align-items:center; gap:10px; padding:10px 16px; border-radius:28px; font-size:13px; font-weight:500; box-shadow:0 4px 16px rgba(0,0,0,.2); pointer-events:all; transition:all .2s }
.nav-progress .status-nav-inner { background:var(--green); color:#fff }
.nav-risk     .status-nav-inner { background:var(--yellow); color:#0a0800 }
.nav-overdue  .status-nav-inner { background:var(--red); color:#fff }
.status-nav-icon  { font-size:15px }
.status-nav-text  { white-space:nowrap }
.status-nav-text b{ font-weight:700 }
.status-nav-btn   { background:rgba(255,255,255,.2); border:1px solid rgba(255,255,255,.4); color:inherit; padding:5px 12px; border-radius:16px; cursor:pointer; font-size:12px; font-weight:600; font-family:inherit; white-space:nowrap; transition:background .15s }
.status-nav-btn:hover { background:rgba(255,255,255,.35) }
.status-nav-close { background:none; border:none; color:inherit; opacity:.8; cursor:pointer; font-size:14px; padding:2px 4px; line-height:1 }
.status-nav-close:hover { opacity:1 }
</style>