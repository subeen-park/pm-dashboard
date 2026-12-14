<template>
  <div class="planner">
    <!-- 상단 컨트롤 (한 줄) -->
    <div class="pl-toolbar">
      <div class="tb-group">
        <!-- 상태 필터 -->
        <div class="sf-wrap">
          <button class="tb-btn sf-btn" :class="{ filtered: statusFilter }" @click.stop="filterOpen = !filterOpen">
            <i class="sf-dot" :class="'sfd-' + (statusFilter || 'all')"></i>
            상태: {{ statusFilter ? STATUS_LABEL[statusFilter] : '전체' }}
            <b>{{ shownTasks.length }}</b>
            <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
          </button>
          <div v-if="filterOpen" class="sf-menu" @click.stop>
            <button v-for="f in FILTERS" :key="f.key" class="sf-item" :class="{ cur: statusFilter === f.key }"
                    @click="statusFilter = f.key; filterOpen = false">
              <i class="sf-dot" :class="'sfd-' + (f.key || 'all')"></i>
              {{ f.label }}
              <span class="sf-n">{{ f.key ? (statusCounts[f.key] || 0) : tasks.length }}</span>
            </button>
          </div>
        </div>
        <button v-if="statusFilter" class="link-reset" @click="statusFilter = ''">필터 해제</button>

        <span class="tb-sep"></span>

        <button class="icon-btn" @click="toggleAll" :title="allCollapsed ? '모두 펼치기' : '모두 접기'" :aria-label="allCollapsed ? '모두 펼치기' : '모두 접기'">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <path v-if="allCollapsed" d="M7 15l5 5 5-5M7 9l5-5 5 5"/><path v-else d="M7 20l5-5 5 5M7 4l5 5 5-5"/>
          </svg>
        </button>
      </div>

      <div v-if="mode === 'gantt'" class="tb-group">
        <div class="seg">
          <button v-for="p in PERIODS" :key="p.key" :class="{ on: period === p.key }" @click="setPeriod(p.key)">{{ p.label }}</button>
        </div>
        <div class="range-nav">
          <button class="nav-btn" @click="shift(-1)" :disabled="period === 'all'" aria-label="이전 기간">‹</button>
          <button class="range-label" @click="goToday" title="오늘로 이동">{{ rangeLabel }}</button>
          <button class="nav-btn" @click="shift(1)" :disabled="period === 'all'" aria-label="다음 기간">›</button>
        </div>
        <button class="tb-btn" @click="goToday">오늘</button>
      </div>
    </div>

    <div class="pl-body">
      <div v-if="loading" class="state"><div class="spinner"></div><span>불러오는 중...</span></div>
      <div v-else-if="tasks.length && !shownTasks.length" class="state empty">
        <div class="empty-title">'{{ STATUS_LABEL[statusFilter] }}' 상태인 업무가 없습니다</div>
        <button class="tb-btn" @click="statusFilter = ''">전체 보기</button>
      </div>
      <div v-else-if="!tasks.length" class="state empty">
        <div class="empty-title">등록된 업무가 없습니다</div>
        <div class="empty-sub">엑셀 업로드나 "+ 업무 추가"로 시작하세요</div>
      </div>

      <div v-else class="grid-root" :class="'mode-' + mode">
        <!-- 좌측 표 -->
        <div class="left-pane">
          <table class="wbs-table">
            <colgroup v-if="mode === 'gantt'">
              <col><col style="width:126px"><col style="width:96px"><col style="width:100px"><col style="width:100px"><col style="width:56px">
            </colgroup>
            <colgroup v-else>
              <col style="width:64px"><col><col style="width:92px"><col style="width:140px"><col style="width:66px">
              <col style="width:106px"><col style="width:106px"><col style="width:56px"><col style="width:118px"><col style="width:78px"><col style="width:44px">
            </colgroup>
            <thead>
              <tr v-if="mode === 'gantt'" :style="{ height: HEAD_H + 'px' }">
                <th>업무명</th><th>담당자</th><th class="c">상태</th><th>시작일</th><th>종료일</th><th class="c">진행</th>
              </tr>
              <tr v-else :style="{ height: HEAD_H + 'px' }">
                <th class="c">WBS</th><th>업무명</th><th>파트</th><th>담당자</th><th class="c">등급</th>
                <th>시작일</th><th>종료일</th><th class="c">기간</th><th>진행률</th><th class="c">상태</th><th></th>
              </tr>
            </thead>
            <tbody>
              <template v-for="row in visibleRows" :key="row.key">
                <!-- 항목(그룹) -->
                <tr v-if="row.type === 'group'" class="row-group" :class="{ hover: hoverKey === row.key }"
                    :style="{ height: ROW_H + 'px' }"
                    @mouseenter="hoverKey = row.key" @mouseleave="hoverKey = ''" @click="toggleGroup(row.name)">
                  <template v-if="mode === 'gantt'">
                    <td class="cell-name">
                      <span class="caret" :class="{ shut: isCollapsed(row.name) }">
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
                      </span>
                      <i class="g-dot" :style="{ background: row.color }"></i>
                      <span class="code">{{ row.code }}</span>
                      <span class="g-name">{{ row.name }}</span>
                      <span class="g-cnt">{{ row.count }}</span>
                    </td>
                    <td></td>
                    <td></td>
                    <td class="mono">{{ row.startDate || '-' }}</td>
                    <td class="mono">{{ row.endDate || '-' }}</td>
                    <td class="c mono strong">{{ row.progress }}%</td>
                  </template>
                  <template v-else>
                    <td class="c mono strong">{{ row.code }}</td>
                    <td class="cell-name" colspan="4">
                      <span class="caret" :class="{ shut: isCollapsed(row.name) }">
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
                      </span>
                      <i class="g-dot" :style="{ background: row.color }"></i>
                      <span class="g-name">{{ row.name }}</span>
                      <span class="g-cnt">{{ row.count }}</span>
                    </td>
                    <td class="mono">{{ row.startDate || '-' }}</td>
                    <td class="mono">{{ row.endDate || '-' }}</td>
                    <td class="c mono">{{ row.duration ? row.duration + '일' : '-' }}</td>
                    <td><div class="prog"><div class="pbar"><div class="pfill" :class="'pf-' + row.status" :style="{ width: row.progress + '%' }"></div></div><span class="mono strong">{{ row.progress }}%</span></div></td>
                    <td class="c"><span class="pill" :class="'sp-' + row.status">{{ STATUS_LABEL[row.status] }}</span></td>
                    <td></td>
                  </template>
                </tr>

                <!-- 업무 -->
                <tr v-else class="row-task" :class="{ hover: hoverKey === row.key }" :style="{ height: ROW_H + 'px' }"
                    @mouseenter="hoverKey = row.key" @mouseleave="hoverKey = ''" @click="openDetail(row.task)">
                  <template v-if="mode === 'gantt'">
                    <td class="cell-name sub">
                      <span class="code">{{ row.code }}</span>
                      <span class="t-name" :title="row.task.task">{{ row.task.task }}</span>
                    </td>
                    <td><avatar-stack :value="row.task.assignee" :size="22" show-name empty-text="미지정" /></td>
                    <td class="c st-cell">
                      <button class="pill st-btn" :class="['sp-' + getStatus(row.task), { locked: !canChangeStatus(row.task) }]" :disabled="savingIds.includes(row.task.id) || !canChangeStatus(row.task)" :title="canChangeStatus(row.task) ? '상태 바꾸기' : '업무를 추가한 사람이나 관리자·PM만 바꿀 수 있어요'" @click.stop="openStatus(row.task, $event)">
                        <span v-if="savingIds.includes(row.task.id)" class="mini-spin"></span>
                        {{ STATUS_LABEL[getStatus(row.task)] }}
                        <svg v-if="!savingIds.includes(row.task.id) && canChangeStatus(row.task)" width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
                      </button>
                    </td>
                    <td class="mono">{{ row.task.startDate || '-' }}</td>
                    <td class="mono" :class="dateClass(row.task)">{{ row.task.endDate || '-' }}</td>
                    <td class="c mono">{{ row.task.progress || 0 }}%</td>
                  </template>
                  <template v-else>
                    <td class="c mono muted">{{ row.code }}</td>
                    <td class="cell-name sub"><span class="t-name" :title="row.task.task">{{ row.task.task }}</span></td>
                    <td class="muted">{{ row.task.partname || '-' }}</td>
                    <td><avatar-stack :value="row.task.assignee" :size="22" show-name empty-text="미지정" /></td>
                    <td class="c">
                      <span v-if="row.task.priority" class="chip" :class="priorityCls(row.task.priority)">{{ row.task.priority }}</span>
                      <span v-else class="muted">-</span>
                    </td>
                    <td class="mono">{{ row.task.startDate || '-' }}</td>
                    <td class="mono" :class="dateClass(row.task)">{{ row.task.endDate || '-' }}</td>
                    <td class="c mono">{{ row.duration ? row.duration + '일' : '-' }}</td>
                    <td><div class="prog"><div class="pbar"><div class="pfill" :class="'pf-' + getStatus(row.task)" :style="{ width: (row.task.progress || 0) + '%' }"></div></div><span class="mono">{{ row.task.progress || 0 }}%</span></div></td>
                    <td class="c st-cell">
                      <button class="pill st-btn" :class="['sp-' + getStatus(row.task), { locked: !canChangeStatus(row.task) }]" :disabled="savingIds.includes(row.task.id) || !canChangeStatus(row.task)" :title="canChangeStatus(row.task) ? '상태 바꾸기' : '업무를 추가한 사람이나 관리자·PM만 바꿀 수 있어요'" @click.stop="openStatus(row.task, $event)">
                        <span v-if="savingIds.includes(row.task.id)" class="mini-spin"></span>
                        {{ STATUS_LABEL[getStatus(row.task)] }}
                        <svg v-if="!savingIds.includes(row.task.id) && canChangeStatus(row.task)" width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
                      </button>
                    </td>
                    <td class="c action">
                      <button v-if="canEditTask(row.task)" class="dot-btn" @click.stop="toggleMenu(row.task.id, $event)" aria-label="더보기">⋯</button>
                    </td>
                  </template>
                </tr>
              </template>
            </tbody>
          </table>
        </div>

        <!-- 우측 간트 -->
        <div v-if="mode === 'gantt'" class="right-pane" ref="rightPane">
          <div class="g-head" :style="{ height: HEAD_H + 'px' }">
            <div class="g-month-row">
              <div v-for="m in monthGroups" :key="m.key" class="g-month" :style="{ width: m.count * CW + 'px' }">{{ m.label }}</div>
            </div>
            <div class="g-day-row">
              <div v-for="d in dates" :key="d.key" class="g-day"
                   :class="{ today: d.isToday, sat: d.wday === 6, sun: d.wday === 0, thin: CW < 18 }"
                   :style="{ width: CW + 'px' }">
                <template v-if="CW >= 18 || d.day === 1 || d.wday === 1">{{ d.day }}</template>
              </div>
            </div>
          </div>

          <div class="g-body" :style="bodyGridStyle">
            <!-- 주말 음영 / 오늘선 -->
            <div v-for="w in weekendCols" :key="'we' + w.key" class="g-weekend" :style="{ left: w.left + 'px', width: CW + 'px' }"></div>
            <div v-if="todayLeft !== null" class="g-today" :style="{ left: todayLeft + 'px' }"></div>

            <div v-for="row in visibleRows" :key="'b' + row.key" class="g-row"
                 :class="{ hover: hoverKey === row.key, grp: row.type === 'group' }"
                 :style="{ height: ROW_H + 'px' }"
                 @mouseenter="hoverKey = row.key" @mouseleave="hoverKey = ''">
              <!-- 항목 요약 막대 -->
              <div v-if="row.type === 'group' && row.bar" class="bar-group"
                   :style="{ left: row.bar.left + 'px', width: row.bar.width + 'px', '--c': row.color }"
                   :title="barTitle(row)" @click="toggleGroup(row.name)">
                <div class="bg-fill" :style="{ width: row.progress + '%' }"></div>
                <span class="bg-label">{{ row.name }}</span>
              </div>

              <!-- 업무 막대 -->
              <template v-else-if="row.type === 'task' && row.bar">
                <div class="bar" :class="{ done: getStatus(row.task) === 'done', clipL: row.bar.clipL, clipR: row.bar.clipR }"
                     :style="{ left: row.bar.left + 'px', width: row.bar.width + 'px', '--c': row.color }"
                     :title="barTitle(row)" @click="openDetail(row.task)">
                  <div class="bar-fill" :style="{ width: (row.task.progress || 0) + '%' }"></div>
                  <span v-if="row.bar.width >= 64" class="bar-label">
                    <svg v-if="getStatus(row.task) === 'done'" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>
                    {{ row.task.task }}
                  </span>
                </div>
                <div class="bar-after" :style="afterStyle(row)">
                  <span v-if="row.bar.width < 64" class="after-label">{{ row.task.task }}</span>
                  <avatar-stack v-if="row.task.assignee" :value="row.task.assignee" :size="20" />
                  <span v-if="getStatus(row.task) === 'overdue'" class="flag f-over">지연</span>
                  <span v-else-if="getStatus(row.task) === 'risk'" class="flag f-risk">D-{{ dLeft(row.task) }}</span>
                </div>
              </template>
              <!-- 보이는 기간 밖에 있는 업무 -->
              <span v-else-if="row.type === 'task' && row.out" class="out-hint" :class="'out-' + row.out.side" @click="jumpTo(row.out.date)">
                <template v-if="row.out.side === 'left'">‹ {{ row.out.label }}</template>
                <template v-else>{{ row.out.label }} ›</template>
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ⋯ 메뉴 -->
    <div v-if="activeMenuId" class="dropdown-menu" :style="menuPos" @click.stop>
      <button class="dropdown-item" @click="handleEdit(menuTask)">수정</button>
      <button v-if="canDelete(menuTask)" class="dropdown-item danger" @click="handleDelete(menuTask)">삭제</button>
    </div>

    <!-- 상태 바꾸기 -->
    <div v-if="statusMenu.task" class="status-menu" :style="statusMenu.pos" @click.stop>
      <div class="sm-title">상태 바꾸기</div>
      <button v-for="o in STATUS_OPTIONS" :key="o" class="sm-item" :class="{ cur: chosenStatus(statusMenu.task) === o }" @click="pickStatus(o)">
        <i class="sm-dot" :class="'smd-' + o"></i>{{ o }}
        <svg v-if="chosenStatus(statusMenu.task) === o" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>
      </button>
      <div class="sm-hint">마감 임박·지연은 종료일 기준으로 자동 표시돼요</div>
    </div>

    <confirm-modal :open="confirm.open" :title="confirm.title" :description="confirm.desc"
      confirm-text="삭제" variant="danger" :loading="confirm.loading"
      @confirm="doConfirm" @cancel="cancelConfirm" />

    <!-- 업무 상세 -->
    <div v-if="detailTask" class="detail-overlay" @click.self="detailTask = null">
      <div class="detail-popup">
        <div class="dp-head">
          <span class="dp-code mono">{{ detailTask._code }}</span>
          <span class="dp-title">{{ detailTask.task }}</span>
          <button class="dp-close" @click="detailTask = null" aria-label="닫기">✕</button>
        </div>
        <div class="dp-body">
          <div class="dp-row"><span class="dk">항목</span><span>{{ detailTask.group || '-' }}</span></div>
          <div class="dp-row"><span class="dk">파트</span><span>{{ detailTask.partname || '-' }}</span></div>
          <div class="dp-row"><span class="dk">담당자</span><avatar-stack :value="detailTask.assignee" :max="4" :size="22" show-name empty-text="미지정" /></div>
          <div class="dp-row" v-if="detailTask.priority"><span class="dk">등급</span><span class="chip" :class="priorityCls(detailTask.priority)">{{ detailTask.priority }}</span></div>
          <div class="dp-row"><span class="dk">기간</span><span class="mono">{{ detailTask.startDate || '-' }} ~ {{ detailTask.endDate || '-' }}</span></div>
          <div class="dp-row"><span class="dk">진행률</span>
            <div class="prog wide"><div class="pbar"><div class="pfill" :class="'pf-' + getStatus(detailTask)" :style="{ width: (detailTask.progress || 0) + '%' }"></div></div><span class="mono strong">{{ detailTask.progress || 0 }}%</span></div>
          </div>
          <div class="dp-row"><span class="dk">상태</span><span class="pill" :class="'sp-' + getStatus(detailTask)">{{ STATUS_LABEL[getStatus(detailTask)] }}</span>
            <span v-if="detailTask.statusLabel && detailTask.statusLabel !== STATUS_LABEL[getStatus(detailTask)]" class="muted sm">(엑셀: {{ detailTask.statusLabel }})</span>
          </div>
          <div class="dp-row" v-if="detailTask.jira"><span class="dk">Jira</span><span>{{ detailTask.jira }}</span></div>
          <div class="dp-row top" v-if="detailTask.note"><span class="dk">메모</span><span class="pre">{{ detailTask.note }}</span></div>
        </div>
        <div class="dp-actions">
          <button v-if="canDelete(detailTask)" class="btn btn-danger-ghost" @click="handleDelete(detailTask)">삭제</button>
          <div style="flex:1"></div>
          <button class="btn btn-ghost" @click="detailTask = null">닫기</button>
          <button v-if="canEditTask(detailTask)" class="btn btn-primary" @click="handleEdit(detailTask)">수정</button>
          <button v-else-if="canChangeStatus(detailTask)" class="btn btn-primary" @click="handleEdit(detailTask)">진행률·상태 바꾸기</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { getStatus, today, STATUS_LABEL, STATUS_OPTIONS, chosenStatus } from '../utils.js'
import { groupColorMap, groupStatus } from '../wbsKit.js'
import ConfirmModal from './ConfirmModal.vue'
import AvatarStack from './AvatarStack.vue'
import { canEdit, canEditTask, canChangeStatus, canDelete } from '../auth.js'

const PERIODS = [
  { key: 'week',    label: '2주',   days: 14, back: 3,  step: 7 },
  { key: 'month',   label: '1개월', days: 35, back: 7,  step: 14 },
  { key: 'quarter', label: '3개월', days: 91, back: 14, step: 30 },
  { key: 'all',     label: '전체',  days: 0,  back: 0,  step: 0 },
]
const FILTERS = [
  { key: '', label: '전체' }, { key: 'pending', label: '대기' }, { key: 'progress', label: '진행중' },
  { key: 'risk', label: '마감 임박' }, { key: 'overdue', label: '지연' }, { key: 'done', label: '완료' }, { key: 'hold', label: '보류' },
]
const GANTT_KEY = 'wbs-show-gantt'
const ROW_H = 40
const HEAD_H = 52

const toDate = s => (s ? new Date(s + 'T00:00:00') : null)
const pad = n => String(n).padStart(2, '0')
const keyOf = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
const addDays = (d, n) => { const r = new Date(d); r.setDate(r.getDate() + n); return r }
const daysBetween = (a, b) => Math.round((toDate(b) - toDate(a)) / 86400000) + 1

export default {
  name: 'WBSPlanner',
  components: { ConfirmModal, AvatarStack },
  props: {
    tasks: { type: Array, default: () => [] },
    loading: { type: Boolean, default: false },
    savingIds: { type: Array, default: () => [] },
  },
  emits: ['edit', 'delete', 'status'],
  data() {
    const showGantt = true  // 표만 보기는 없앰 (표 + 간트 고정)
    return {
      PERIODS, STATUS_LABEL, STATUS_OPTIONS, FILTERS, ROW_H, HEAD_H,
      showGantt, statusFilter: '', filterOpen: false, statusMenu: { task: null, pos: {} },
      period: 'month', offset: 0, todayStr: today(),
      collapsed: [], hoverKey: '',
      detailTask: null, activeMenuId: null, menuPos: {},
      confirm: { open: false, title: '', desc: '', loading: false, action: null },
      rightPaneWidth: 900,
    }
  },
  computed: {
    editor() { return canEdit() },
    mode() { return this.showGantt ? 'gantt' : 'list' },
    statusCounts() {
      const c = {}
      this.tasks.forEach(t => { const k = getStatus(t); c[k] = (c[k] || 0) + 1 })
      return c
    },
    shownTasks() { return this.statusFilter ? this.tasks.filter(t => getStatus(t) === this.statusFilter) : this.tasks },
    colors() { return groupColorMap(this.tasks) },
    groupCount() { return Object.keys(this.colors).length },
    shownGroupCount() { return this.allRows.filter(r => r.type === 'group').length },
    allCollapsed() { return this.groupCount > 0 && this.collapsed.length >= this.groupCount },
    menuTask() { return this.tasks.find(t => t.id === this.activeMenuId) },

    // ── 기간 ──
    rangeStart() {
      const t = toDate(this.todayStr)
      if (this.period === 'all') {
        const s = this.tasks.map(x => x.startDate || x.endDate).filter(Boolean).sort()
        return s[0] ? addDays(toDate(s[0]), -2) : addDays(t, -7)
      }
      const p = PERIODS.find(x => x.key === this.period)
      return addDays(t, -p.back + this.offset)
    },
    rangeEnd() {
      if (this.period === 'all') {
        const e = this.tasks.map(x => x.endDate || x.startDate).filter(Boolean).sort()
        const end = e.length ? addDays(toDate(e[e.length - 1]), 2) : addDays(this.rangeStart, 30)
        return end > this.rangeStart ? end : addDays(this.rangeStart, 30)
      }
      const p = PERIODS.find(x => x.key === this.period)
      return addDays(this.rangeStart, p.days - 1)
    },
    dates() {
      const out = []
      for (let d = new Date(this.rangeStart); d <= this.rangeEnd; d = addDays(d, 1)) {
        const k = keyOf(d)
        out.push({ key: k, date: d, day: d.getDate(), wday: d.getDay(), isToday: k === this.todayStr })
      }
      return out
    },
    // 하루 칸 폭 = 오른쪽 영역 폭 / 날짜 수 (가로 스크롤 없음)
    CW() { return Math.max(4, (Math.max(300, this.rightPaneWidth) - 1) / Math.max(1, this.dates.length)) },
    monthGroups() {
      const out = []
      this.dates.forEach(d => {
        const k = d.date.getFullYear() + '-' + d.date.getMonth()
        const last = out[out.length - 1]
        if (last && last.key === k) last.count++
        else out.push({ key: k, label: `${d.date.getFullYear()}.${pad(d.date.getMonth() + 1)}`, count: 1 })
      })
      return out
    },
    weekendCols() {
      if (this.CW < 6) return []
      return this.dates.map((d, i) => ({ ...d, left: i * this.CW })).filter(d => d.wday === 0 || d.wday === 6)
    },
    todayLeft() {
      const i = this.dates.findIndex(d => d.isToday)
      return i < 0 ? null : i * this.CW + this.CW / 2
    },
    bodyGridStyle() {
      if (this.CW < 10) return {}
      return { backgroundImage: `repeating-linear-gradient(to right, transparent 0, transparent ${this.CW - 1}px, var(--border) ${this.CW - 1}px, var(--border) ${this.CW}px)` }
    },
    rangeLabel() {
      const s = this.rangeStart, e = this.rangeEnd
      return `${s.getFullYear()}.${pad(s.getMonth() + 1)}.${pad(s.getDate())} – ${pad(e.getMonth() + 1)}.${pad(e.getDate())}`
    },

    // ── 행 ──
    allRows() {
      const groups = {}, order = []
      this.shownTasks.forEach(t => {
        const g = t.group || '미분류'
        if (!groups[g]) { groups[g] = []; order.push(g) }
        groups[g].push(t)
      })
      const rows = []
      order.forEach((g, gi) => {
        const list = groups[g]
        const starts = list.map(t => t.startDate || t.endDate).filter(Boolean).sort()
        const ends = list.map(t => t.endDate || t.startDate).filter(Boolean).sort()
        const gs = starts[0] || null, ge = ends[ends.length - 1] || null
        const withCode = list.find(t => t.wbsCode && /^\d+\./.test(t.wbsCode))
        const num = withCode ? withCode.wbsCode.split('.')[0] : Object.keys(this.colors).indexOf(g) + 1 || gi + 1
        rows.push({
          type: 'group', key: 'g-' + g, name: g, code: num + '.0', color: this.colors[g], count: list.length,
          progress: Math.round(list.reduce((s, t) => s + (t.progress || 0), 0) / list.length),
          status: groupStatus(list), startDate: gs, endDate: ge,
          duration: gs && ge ? daysBetween(gs, ge) : null, bar: this.barRange(gs, ge),
        })
        list.forEach((t, ti) => {
          const code = t.wbsCode || `${num}.${ti + 1}`
          t._code = code
          const s = t.startDate || t.endDate, e = t.endDate || t.startDate
          rows.push({
            type: 'task', key: 't-' + t.id, group: g, code, task: t, color: this.colors[g],
            duration: s && e ? daysBetween(s, e) : null, bar: this.barRange(s, e), out: this.outside(s, e),
          })
        })
      })
      return rows
    },
    visibleRows() { return this.allRows.filter(r => r.type === 'group' || !this.collapsed.includes(r.group)) },
  },
  watch: {
    mode() { this.$nextTick(() => this.observe()) },
    loading() { this.$nextTick(() => this.observe()) },
    tasks() { this.$nextTick(() => this.observe()) },
  },
  mounted() {
    document.addEventListener('click', this.closeMenu)
    window.addEventListener('resize', this.measure)
    this.$nextTick(() => this.observe())
  },
  beforeUnmount() {
    document.removeEventListener('click', this.closeMenu)
    window.removeEventListener('resize', this.measure)
    if (this._ro) this._ro.disconnect()
  },
  methods: {
    getStatus, chosenStatus, canChangeStatus, canEditTask, canDelete,
    toggleGantt() {
      this.showGantt = !this.showGantt
      try { localStorage.setItem(GANTT_KEY, this.showGantt ? '1' : '0') } catch (e) { /* 무시 */ }
    },
    openStatus(t, e) {
      if (this.statusMenu.task && this.statusMenu.task.id === t.id) { this.statusMenu = { task: null, pos: {} }; return }
      const r = e.currentTarget.getBoundingClientRect()
      const top = r.bottom + 230 > window.innerHeight ? r.top - 226 : r.bottom + 4
      this.statusMenu = { task: t, pos: { top: top + 'px', left: Math.max(8, r.left + r.width / 2 - 100) + 'px' } }
    },
    pickStatus(label) {
      const t = this.statusMenu.task
      this.statusMenu = { task: null, pos: {} }
      if (t && chosenStatus(t) !== label) this.$emit('status', { task: t, label })
    },
    // ── 레이아웃 ──
    measure() { const el = this.$refs.rightPane; if (el && el.clientWidth) this.rightPaneWidth = el.clientWidth },
    observe() {
      const el = this.$refs.rightPane
      if (!el) return
      this.measure()
      if (this._ro) this._ro.disconnect()
      if (typeof ResizeObserver !== 'undefined') { this._ro = new ResizeObserver(() => this.measure()); this._ro.observe(el) }
    },
    setPeriod(p) { this.period = p; this.offset = 0 },
    shift(dir) { const p = PERIODS.find(x => x.key === this.period); this.offset += dir * p.step },
    goToday() { if (this.period === 'all') this.period = 'month'; this.offset = 0 },
    barRange(s, e) {
      if (!s || !e) return null
      const ds = toDate(s), de = toDate(e)
      const a = ds <= de ? ds : de, b = ds <= de ? de : ds
      if (b < this.rangeStart || a > this.rangeEnd) return null
      const vs = a < this.rangeStart ? this.rangeStart : a
      const ve = b > this.rangeEnd ? this.rangeEnd : b
      const off = Math.round((vs - this.rangeStart) / 86400000)
      const len = Math.round((ve - vs) / 86400000) + 1
      return { left: off * this.CW + 1, width: Math.max(6, len * this.CW - 2), clipL: a < this.rangeStart, clipR: b > this.rangeEnd }
    },
    // 기간 밖 업무: 어느 쪽에 있는지 + 그 날짜로 이동
    outside(s, e) {
      if (!s || !e) return null
      const a = s <= e ? s : e, b = s <= e ? e : s
      const md = k => k.slice(5).replace('-', '/')
      if (toDate(b) < this.rangeStart) return { side: 'left', date: a, label: `${md(a)}~${md(b)}` }
      if (toDate(a) > this.rangeEnd) return { side: 'right', date: a, label: `${md(a)}~${md(b)}` }
      return null
    },
    jumpTo(dateKey) {
      if (this.period === 'all') return
      const p = PERIODS.find(x => x.key === this.period)
      this.offset = Math.round((toDate(dateKey) - toDate(this.todayStr)) / 86400000) + p.back - 2
    },
    afterStyle(row) {
      const right = row.bar.left + row.bar.width
      // 오른쪽 끝에 붙으면 막대 왼쪽에 표시
      if (right + 150 > this.rightPaneWidth) return { right: (this.rightPaneWidth - row.bar.left + 6) + 'px', flexDirection: 'row-reverse' }
      return { left: right + 6 + 'px' }
    },
    // ── 접기 ──
    isCollapsed(g) { return this.collapsed.includes(g) },
    toggleGroup(g) { this.collapsed = this.isCollapsed(g) ? this.collapsed.filter(x => x !== g) : [...this.collapsed, g] },
    toggleAll() { this.collapsed = this.allCollapsed ? [] : Object.keys(this.colors) },
    // ── 표시 ──
    dLeft(t) { return Math.round((toDate(t.endDate) - toDate(this.todayStr)) / 86400000) },
    dateClass(t) {
      if (!t.endDate) return 'muted'
      const st = getStatus(t)
      return st === 'overdue' ? 'date-over' : st === 'risk' ? 'date-soon' : ''
    },
    barTitle(row) {
      if (row.type === 'group') return `${row.code} ${row.name}\n${row.startDate} ~ ${row.endDate} · ${row.progress}%`
      const t = row.task
      return `${row.code} ${t.task}\n${t.startDate || '?'} ~ ${t.endDate || '?'} · ${t.progress || 0}%${t.assignee ? '\n담당: ' + t.assignee : ''}`
    },
    priorityCls(p) {
      const s = String(p || '').trim()
      if (/특급|최우선|긴급|urgent|critical/i.test(s)) return 'pri-urgent'
      if (/고급|상|high/i.test(s)) return 'pri-high'
      if (/중급|중|mid|medium/i.test(s)) return 'pri-mid'
      if (/하급|하|low/i.test(s)) return 'pri-low'
      return 'pri-default'
    },
    openDetail(t) { this.detailTask = t },
    // ── 메뉴 / 삭제 ──
    toggleMenu(id, e) {
      if (this.activeMenuId === id) { this.activeMenuId = null; return }
      const r = e.currentTarget.getBoundingClientRect()
      this.menuPos = { top: r.bottom + 4 + 'px', left: r.right - 110 + 'px' }
      this.activeMenuId = id
    },
    closeMenu(e) {
      if (e && e.target.closest && e.target.closest('.dropdown-menu, .dot-btn, .status-menu, .st-btn')) return
      this.activeMenuId = null
      this.statusMenu = { task: null, pos: {} }
      this.filterOpen = false
    },
    handleEdit(t) { this.activeMenuId = null; this.detailTask = null; this.$emit('edit', t) },
    handleDelete(t) {
      this.activeMenuId = null
      const name = String(t.task || '').replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]))
      this.confirm = {
        open: true, title: '업무 삭제', desc: `<b>${name}</b> 업무를 삭제하시겠습니까?`, loading: false,
        action: async () => { await this.$emit('delete', t.id); this.detailTask = null },
      }
    },
    async doConfirm() {
      if (!this.confirm.action) { this.cancelConfirm(); return }
      try { this.confirm.loading = true; await this.confirm.action() } finally { this.cancelConfirm() }
    },
    cancelConfirm() { this.confirm = { open: false, title: '', desc: '', loading: false, action: null } },
  },
}
</script>

<style scoped>
.planner { display: flex; flex-direction: column; gap: 12px }

/* 툴바 */
.pl-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap }
.tb-group { display: flex; align-items: center; gap: 8px }
.tb-btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 7px 13px; border: 1px solid var(--border2); border-radius: 8px; background: var(--bg2);
  font-size: 13px; font-weight: 600; color: var(--text); cursor: pointer; font-family: inherit;
}
.tb-btn:hover { background: var(--bg3) }
.tb-count { font-size: 13px; color: var(--muted); font-weight: 500; margin-left: 4px }
.seg { display: flex; background: var(--bg3); border-radius: 8px; padding: 3px }
.seg button {
  padding: 5px 13px; border: none; border-radius: 6px; background: transparent;
  font-size: 13px; font-weight: 600; color: var(--text-sub); cursor: pointer; font-family: inherit;
}
.seg button.on { background: var(--bg2); color: var(--text); box-shadow: 0 1px 3px rgba(0,0,0,.08) }
.nav-btn {
  width: 32px; height: 32px; border: 1px solid var(--border2); border-radius: 8px; background: var(--bg2);
  font-size: 18px; color: var(--text); cursor: pointer; font-family: inherit;
}
.nav-btn:hover:not(:disabled) { background: var(--bg3) }
.nav-btn:disabled { opacity: .35; cursor: default }
.range-label { font-size: 13px; font-weight: 700; color: var(--text); min-width: 132px; text-align: center; white-space: nowrap }
.legend { gap: 12px }
.lg { display: inline-flex; align-items: center; gap: 5px; font-size: 12.5px; color: var(--text-sub); font-weight: 500 }
.lg i { width: 10px; height: 10px; border-radius: 3px }

.tb-btn.active { border-color: var(--primary); color: var(--primary); background: var(--primary-dim) }

/* 상태 필터 (드롭다운) */
.sf-wrap { position: relative }
.sf-btn b { font-size: 12px; color: var(--muted); font-weight: 700 }
.sf-btn.filtered { border-color: var(--primary); background: var(--primary-dim); color: var(--primary) }
.sf-btn.filtered b { color: var(--primary) }
.sf-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; flex-shrink: 0 }
.sfd-all { background: var(--text-sub) } .sfd-pending { background: var(--faint) } .sfd-progress { background: var(--primary) }
.sfd-risk { background: var(--yellow) } .sfd-overdue { background: var(--red) } .sfd-done { background: var(--green) } .sfd-hold { background: var(--muted) }
.sf-menu {
  position: absolute; top: calc(100% + 6px); left: 0; z-index: 20; width: 190px; padding: 5px;
  background: var(--bg2); border: 1px solid var(--border2); border-radius: 10px; box-shadow: var(--shadow-lg);
}
.sf-item {
  width: 100%; display: flex; align-items: center; gap: 9px; padding: 8px 10px; border: none; background: none;
  border-radius: 7px; cursor: pointer; font-family: inherit; font-size: 13.5px; font-weight: 600; color: var(--text); text-align: left;
}
.sf-item:hover { background: var(--bg3) }
.sf-item.cur { color: var(--primary); background: var(--primary-dim) }
.sf-n { margin-left: auto; font-size: 12.5px; color: var(--muted); font-weight: 700 }
.link-reset { border: none; background: none; color: var(--muted); font-size: 12.5px; font-weight: 600; cursor: pointer; font-family: inherit; padding: 4px; text-decoration: underline }
.link-reset:hover { color: var(--text) }
.tb-sep { width: 1px; height: 20px; background: var(--border2); margin: 0 4px }
.icon-btn {
  width: 34px; height: 34px; display: inline-flex; align-items: center; justify-content: center;
  border: 1px solid var(--border2); border-radius: 8px; background: var(--bg2); color: var(--text-sub); cursor: pointer;
}
.icon-btn:hover { background: var(--bg3); color: var(--text) }
.range-nav { display: flex; align-items: center; border: 1px solid var(--border2); border-radius: 8px; background: var(--bg2); overflow: hidden }
.range-nav .nav-btn { border: none; border-radius: 0; width: 30px; height: 32px }
.range-nav .range-label { border: none; background: none; cursor: pointer; font-family: inherit; padding: 0 6px; min-width: 132px; height: 32px }
.range-nav .range-label:hover { color: var(--primary) }

/* (구) 상태 필터 칩 */
.st-filter { display: flex; align-items: center; gap: 6px; flex-wrap: wrap }
.sf-label { font-size: 13px; font-weight: 700; color: var(--text-sub); margin-right: 4px }
.sf-chip {
  display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border-radius: 99px;
  border: 1px solid var(--border2); background: var(--bg2); cursor: pointer; font-family: inherit;
  font-size: 13px; font-weight: 600; color: var(--text-sub);
}
.sf-chip b { font-size: 12px; font-weight: 700; color: var(--muted) }
.sf-chip:hover { background: var(--bg3) }
.sf-chip.on { background: var(--text); border-color: var(--text); color: var(--bg2) }
.sf-chip.on b { color: inherit; opacity: .7 }
.sf-chip.on.sfc-overdue { background: var(--red); border-color: var(--red); color: #fff }
.sf-chip.on.sfc-risk { background: var(--yellow); border-color: var(--yellow); color: #fff }
.sf-chip.on.sfc-done { background: var(--green); border-color: var(--green); color: #fff }
.sf-chip.on.sfc-progress { background: var(--primary); border-color: var(--primary); color: #fff }

/* 상태 바꾸기 */
.st-cell { overflow: visible !important }
.pill.st-btn { display: inline-flex; align-items: center; gap: 4px; border: none; cursor: pointer; font-family: inherit; transition: filter .12s }
.st-btn:hover:not(:disabled) { filter: brightness(.94); box-shadow: 0 0 0 1px currentColor inset }
.st-btn:disabled { cursor: wait }
.st-btn.locked:disabled { cursor: default }
.mini-spin { width: 10px; height: 10px; border: 2px solid currentColor; border-top-color: transparent; border-radius: 50%; animation: spin .7s linear infinite; display: inline-block }
.status-menu {
  position: fixed; z-index: 999; width: 200px; padding: 6px;
  background: var(--bg2); border: 1px solid var(--border2); border-radius: 11px; box-shadow: var(--shadow-lg);
}
.sm-title { font-size: 12px; font-weight: 700; color: var(--muted); padding: 6px 10px 4px }
.sm-item {
  width: 100%; display: flex; align-items: center; gap: 9px; padding: 9px 10px; border: none; background: none;
  border-radius: 7px; cursor: pointer; font-family: inherit; font-size: 14px; font-weight: 600; color: var(--text); text-align: left;
}
.sm-item svg { margin-left: auto; color: var(--primary) }
.sm-item:hover { background: var(--bg3) }
.sm-item.cur { color: var(--primary) }
.sm-dot { width: 9px; height: 9px; border-radius: 50% }
.smd-대기 { background: var(--faint) } .smd-진행중 { background: var(--primary) } .smd-완료 { background: var(--green) } .smd-보류 { background: var(--text-sub) }
.sm-hint { font-size: 11.5px; color: var(--muted); padding: 6px 10px 4px; border-top: 1px solid var(--border); margin-top: 4px; line-height: 1.5 }

/* 본문 */
.pl-body { background: var(--bg2); border: 1px solid var(--border); border-radius: 12px; overflow: hidden }
.state { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; padding: 80px 20px; color: var(--muted); font-size: 13px }
.spinner { width: 22px; height: 22px; border: 2px solid var(--bg3); border-top-color: var(--primary); border-radius: 50%; animation: spin 1s linear infinite }
@keyframes spin { to { transform: rotate(360deg) } }
.empty-title { font-size: 15px; font-weight: 700; color: var(--text) }
.empty-sub { font-size: 13px }

/* 세로 스크롤은 한 곳에서 — 좌우 행이 항상 같이 움직임 */
.grid-root { display: flex; max-height: calc(100vh - 250px); overflow-y: auto; overflow-x: hidden }
.left-pane { flex: 0 0 680px; border-right: 1px solid var(--border2) }
.mode-list .left-pane { flex: 1 1 auto; border-right: none }
.right-pane { flex: 1 1 0; min-width: 0; position: relative }

/* 표 */
.wbs-table { width: 100%; border-collapse: collapse; table-layout: fixed }
.wbs-table thead th {
  position: sticky; top: 0; z-index: 3; background: var(--bg3);
  text-align: left; padding: 0 10px; font-size: 12.5px; font-weight: 700; color: var(--text-sub);
  border-bottom: 1px solid var(--border2); white-space: nowrap; box-sizing: border-box;
}
.wbs-table th.c, .wbs-table td.c { text-align: center }
.wbs-table tbody td {
  padding: 0 10px; font-size: 13.5px; color: var(--text); white-space: nowrap;
  border-bottom: 1px solid var(--border); vertical-align: middle; overflow: hidden;
}
.mode-list .wbs-table tbody td + td, .mode-list .wbs-table thead th + th { border-left: 1px solid var(--border) }
.wbs-table td.mono { font-size: 13px; text-overflow: clip }
.row-group { cursor: pointer; background: var(--bg2) }
.row-group td { font-weight: 700 }
.row-task { cursor: pointer }
.row-group.hover, .row-task.hover { background: var(--primary-dim) }
.cell-name { overflow: hidden; text-overflow: ellipsis }
.cell-name.sub { padding-left: 34px }
.mode-list .cell-name.sub { padding-left: 14px }
.caret { display: inline-flex; width: 16px; color: var(--muted); transition: transform .15s; vertical-align: -1px }
.caret.shut { transform: rotate(-90deg) }
.g-dot { display: inline-block; width: 9px; height: 9px; border-radius: 3px; margin: 0 7px 0 4px; vertical-align: 0 }
.g-name { font-size: 14px; font-weight: 800; color: var(--text); letter-spacing: -.01em }
.g-cnt { margin-left: 6px; font-size: 12px; font-weight: 600; color: var(--muted) }
.code { font-family: 'JetBrains Mono', monospace; font-size: 12px; color: var(--muted); font-weight: 600; margin-right: 8px }
.t-name { font-weight: 500 }
.mono { font-family: 'JetBrains Mono', monospace; font-weight: 500 }
.strong { font-weight: 700 }
.muted { color: var(--muted) }
.sm { font-size: 12px; margin-left: 6px }
.date-over { color: var(--red); font-weight: 700 }
.date-soon { color: var(--yellow); font-weight: 700 }

.prog { display: flex; align-items: center; gap: 7px }
.prog.wide { flex: 1; max-width: 220px }
.pbar { flex: 1; height: 6px; background: var(--bg4); border-radius: 99px; overflow: hidden; min-width: 30px }
.pfill { height: 100%; border-radius: 99px }
.prog .mono { font-size: 12.5px; min-width: 34px; text-align: right }
.pf-done { background: var(--green) } .pf-progress { background: var(--primary) }
.pf-risk { background: var(--yellow) } .pf-overdue { background: var(--red) } .pf-pending { background: var(--faint) }

.pill, .chip { display: inline-block; padding: 3px 8px; border-radius: 6px; font-size: 12px; font-weight: 700; white-space: nowrap }
.sp-done { background: var(--green-dim); color: var(--green) }
.sp-progress { background: var(--primary-dim); color: var(--primary) }
.sp-risk { background: var(--yellow-dim); color: var(--yellow) }
.sp-overdue { background: var(--red-dim); color: var(--red) }
.sp-pending { background: var(--bg4); color: var(--text-sub) }
.sp-hold { background: var(--bg4); color: var(--text) }
.pf-hold { background: var(--muted) }
.pri-urgent { background: var(--red-dim); color: var(--red) }
.pri-high { background: var(--yellow-dim); color: var(--yellow) }
.pri-mid { background: var(--primary-dim); color: var(--primary) }
.pri-low { background: var(--green-dim); color: var(--green) }
.pri-default { background: var(--bg4); color: var(--text-sub) }
.lg i.pri-urgent { background: var(--red) } .lg i.pri-high { background: var(--yellow) }
.lg i.pri-mid { background: var(--primary) } .lg i.pri-low { background: var(--green) }

.action { overflow: visible !important }
.dot-btn { background: transparent; border: none; cursor: pointer; color: var(--muted); padding: 4px 8px; border-radius: 6px; font-size: 16px; line-height: 1 }
.dot-btn:hover { background: var(--bg4); color: var(--text) }
.dropdown-menu {
  position: fixed; z-index: 999; min-width: 110px; padding: 4px;
  background: var(--bg2); border: 1px solid var(--border2); border-radius: 9px; box-shadow: var(--shadow-lg);
  display: flex; flex-direction: column;
}
.dropdown-item { background: none; border: none; padding: 8px 12px; text-align: left; font-size: 13px; color: var(--text); cursor: pointer; border-radius: 6px; font-family: inherit; font-weight: 500 }
.dropdown-item:hover { background: var(--bg3) }
.dropdown-item.danger { color: var(--red) }

/* 간트 헤더 */
.g-head { position: sticky; top: 0; z-index: 3; background: var(--bg3); border-bottom: 1px solid var(--border2); box-sizing: border-box; display: flex; flex-direction: column }
.g-month-row { display: flex; height: 24px; border-bottom: 1px solid var(--border) }
.g-month {
  flex-shrink: 0; box-sizing: border-box; padding-left: 8px; display: flex; align-items: center;
  font-size: 12px; font-weight: 700; color: var(--text); border-right: 1px solid var(--border2);
  overflow: hidden; white-space: nowrap;
}
.g-day-row { display: flex; flex: 1 }
.g-day {
  flex-shrink: 0; box-sizing: border-box; display: flex; align-items: center; justify-content: center;
  font-size: 12px; font-weight: 600; color: var(--text-sub); overflow: visible; white-space: nowrap;
}
.g-day.sat { color: var(--primary) } .g-day.sun { color: var(--red) }
.g-day.thin { justify-content: flex-start; font-size: 11px }
.g-day.today { color: #fff; position: relative; z-index: 1 }
.g-day.today::before { content: ''; position: absolute; width: 22px; height: 22px; border-radius: 50%; background: var(--primary); z-index: -1; left: 50%; top: 50%; transform: translate(-50%, -50%) }

/* 간트 본문 */
.g-body { position: relative }
.g-weekend { position: absolute; top: 0; bottom: 0; background: var(--bg3); opacity: .6; pointer-events: none }
.g-today { position: absolute; top: 0; bottom: 0; width: 2px; margin-left: -1px; background: var(--primary); opacity: .55; z-index: 2; pointer-events: none }
.g-row { position: relative; border-bottom: 1px solid var(--border); box-sizing: border-box }
.g-row.hover { background: color-mix(in srgb, var(--primary-dim) 70%, transparent) }

.bar-group {
  position: absolute; top: 11px; height: 18px; border-radius: 4px; cursor: pointer; overflow: hidden;
  background: color-mix(in srgb, var(--c) 22%, var(--bg2));
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--c) 45%, transparent);
}
.bg-fill { position: absolute; inset: 0 auto 0 0; background: color-mix(in srgb, var(--c) 45%, var(--bg2)) }
.bg-label {
  position: relative; display: block; text-align: center; line-height: 18px; padding: 0 8px;
  font-size: 12px; font-weight: 700; color: color-mix(in srgb, var(--c) 75%, #000);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.bar {
  position: absolute; top: 8px; height: 24px; border-radius: 5px; cursor: pointer; overflow: hidden;
  background: color-mix(in srgb, var(--c) 58%, #fff);
  transition: filter .12s;
}
.bar:hover { filter: brightness(.95) }
.bar.clipL { border-top-left-radius: 0; border-bottom-left-radius: 0 }
.bar.clipR { border-top-right-radius: 0; border-bottom-right-radius: 0 }
.bar.done { opacity: .6 }
.bar-fill { position: absolute; inset: 0 auto 0 0; background: var(--c) }
.bar-label {
  position: relative; display: flex; align-items: center; gap: 4px; height: 100%; padding: 0 9px;
  font-size: 12.5px; font-weight: 600; color: #fff; white-space: nowrap; overflow: hidden;
  text-shadow: 0 1px 1px rgba(0,0,0,.18);
}
.bar-after { position: absolute; top: 0; height: 100%; display: flex; align-items: center; gap: 6px; pointer-events: none; white-space: nowrap }
.after-label { font-size: 12.5px; font-weight: 600; color: var(--text) }
.flag { padding: 2px 6px; border-radius: 5px; font-size: 11px; font-weight: 800 }
.f-over { background: var(--red); color: #fff }
.f-risk { background: var(--yellow-dim); color: var(--yellow) }

.out-hint {
  position: absolute; top: 50%; transform: translateY(-50%); cursor: pointer;
  font-size: 12px; font-weight: 600; color: var(--muted); padding: 3px 8px; border-radius: 6px; background: var(--bg3);
}
.out-hint:hover { color: var(--primary); background: var(--primary-dim) }
.out-left { left: 6px } .out-right { right: 6px }
.mode-list .row-group { background: var(--yellow-dim) }

/* 상세 팝업 */
.detail-overlay { position: fixed; inset: 0; background: rgba(15,23,42,.45); backdrop-filter: blur(4px); z-index: 450; display: flex; align-items: center; justify-content: center; padding: 20px }
.detail-popup { background: var(--bg2); border: 1px solid var(--border); border-radius: 14px; width: 480px; max-width: 100%; box-shadow: var(--shadow-lg) }
.dp-head { display: flex; align-items: center; gap: 10px; padding: 18px 22px; border-bottom: 1px solid var(--border) }
.dp-code { font-size: 12px; color: var(--primary); font-weight: 700; background: var(--primary-dim); padding: 3px 8px; border-radius: 6px }
.dp-title { flex: 1; font-size: 16px; font-weight: 800; color: var(--text); letter-spacing: -.02em; word-break: keep-all }
.dp-close { background: none; border: none; color: var(--muted); cursor: pointer; font-size: 15px; padding: 4px 6px; border-radius: 6px }
.dp-close:hover { background: var(--bg3) }
.dp-body { padding: 16px 22px; display: flex; flex-direction: column; gap: 12px }
.dp-row { display: flex; align-items: center; gap: 12px; font-size: 14px; color: var(--text) }
.dp-row.top { align-items: flex-start }
.dk { width: 56px; flex-shrink: 0; font-size: 13px; color: var(--muted); font-weight: 500 }
.pre { white-space: pre-wrap; line-height: 1.55 }
.dp-actions { display: flex; align-items: center; gap: 8px; padding: 14px 22px 18px; border-top: 1px solid var(--border) }
.btn { padding: 9px 16px; border-radius: 9px; font-size: 13.5px; font-weight: 600; cursor: pointer; font-family: inherit; border: none }
.btn-primary { background: var(--primary); color: #fff } .btn-primary:hover { background: var(--primary-hover) }
.btn-ghost { background: var(--bg2); color: var(--text-sub); border: 1px solid var(--border2) } .btn-ghost:hover { background: var(--bg3); color: var(--text) }
.btn-danger-ghost { background: var(--bg2); color: var(--red); border: 1px solid var(--red-dim) } .btn-danger-ghost:hover { background: var(--red-dim) }
</style>
