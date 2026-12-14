<template>
  <div class="cal-page">
    <!-- ───────── 좌측 사이드바 ───────── -->
    <aside class="side">
      <button class="write-btn" @click="openNew()">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
        일정쓰기
      </button>

      <!-- 미니 달력 -->
      <div class="mini">
        <div class="mini-head">
          <span class="mini-title">{{ miniYear }}.{{ pad(miniMonth + 1) }}</span>
          <div class="mini-nav">
            <button @click="miniMove(-1)" aria-label="이전 달">‹</button>
            <button @click="miniMove(1)" aria-label="다음 달">›</button>
          </div>
        </div>
        <div class="mini-grid">
          <span v-for="(w, i) in WEEKDAYS" :key="'mw'+i" class="mini-wd" :class="{ sun: i===0, sat: i===6 }">{{ w }}</span>
          <button v-for="c in miniCells" :key="c.key" class="mini-day"
            :class="{ other: !c.inMonth, today: c.key===todayKey, selected: c.key===cursorKey && c.key!==todayKey, sun: c.wday===0, sat: c.wday===6 }"
            @click="jumpTo(c.key)">
            {{ c.day }}
            <i v-if="miniHas.has(c.key)" class="mini-dot"></i>
          </button>
        </div>
      </div>

      <!-- 내 캘린더 -->
      <div class="cal-section">
        <button class="sec-head" @click="openSec.mine = !openSec.mine">
          <span>내 캘린더</span>
          <svg :class="{ rot: !openSec.mine }" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
        </button>
        <div v-show="openSec.mine" class="cal-list">
          <div v-for="c in calendars" :key="c.id" class="cal-item">
            <label class="cal-check">
              <input type="checkbox" :checked="isOn(c.id)" @change="toggleCal(c.id)" />
              <span class="chk" :style="checkStyle(c.color, isOn(c.id))">
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>
              </span>
              <span class="cal-name" :title="c.name">{{ c.name }}</span>
            </label>
            <div v-if="c.kind !== 'basic'" class="cal-actions">
              <button title="수정" @click="editCalendar(c)">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>
              </button>
              <button v-if="editor" title="삭제" @click="askDeleteCalendar(c)">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6L6 18M6 6l12 12"/></svg>
              </button>
            </div>
          </div>
          <button class="add-cal" @click="newCalendar()">+ 캘린더 추가</button>
        </div>
      </div>

      <!-- WBS 연동 -->
      <div class="cal-section">
        <button class="sec-head" @click="openSec.wbs = !openSec.wbs">
          <span>WBS 연동</span>
          <svg :class="{ rot: !openSec.wbs }" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
        </button>
        <div v-show="openSec.wbs" class="cal-list">
          <div v-for="v in VIRTUALS" :key="v.id" class="cal-item">
            <label class="cal-check">
              <input type="checkbox" :checked="isOn(v.id)" @change="toggleCal(v.id)" />
              <span class="chk" :style="checkStyle(v.color, isOn(v.id))">
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>
              </span>
              <span class="cal-name">{{ v.name }}</span>
            </label>
          </div>

          <!-- 누구의 WBS 작업을 볼지 -->
          <div v-if="isOn('v-tasks')" class="people-box">
            <div class="pb-head">
              <span class="pb-label">작업 볼 사람</span>
              <div class="pb-quick">
                <button :class="{ on: peopleMode === 'me' }" @click="setPeopleMode('me')">내 작업</button>
                <button :class="{ on: peopleMode === 'all' }" @click="setPeopleMode('all')">전체</button>
              </div>
            </div>
            <!-- 팀으로 거르기 -->
            <div v-if="teams.length" class="team-chips">
              <button v-for="t in teams" :key="t.id" :class="{ on: peopleMode === 'team' && peopleTeam === t.id }"
                      @click="pickTeam(t.id)">{{ t.name }}</button>
            </div>
            <div v-if="!tasksLoaded" class="side-hint">불러오는 중...</div>
            <div v-else-if="!listedPeople.length" class="side-hint">{{ peopleMode === 'team' ? '이 팀 사람의 WBS 작업이 없습니다' : '담당자가 지정된 WBS 작업이 없습니다' }}</div>
            <div v-else class="people-list">
              <label v-for="pp in listedPeople" :key="pp.name" class="person">
                <input type="checkbox" :checked="isPersonOn(pp.name)" @change="togglePerson(pp.name)" />
                <span class="p-chk" :class="{ on: isPersonOn(pp.name) }">
                  <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>
                </span>
                <span class="p-av" :style="{ background: avatarColor(pp.name) }">{{ initials(pp.name) }}</span>
                <span class="p-name">{{ pp.name }}<em v-if="pp.name === me">나</em></span>
                <span class="p-cnt">{{ pp.count }}</span>
              </label>
            </div>
          </div>
          <p class="side-hint">WBS 보드의 프로젝트 마감일과 작업 기간이 자동으로 표시됩니다.</p>
        </div>
      </div>
    </aside>

    <!-- ───────── 메인 ───────── -->
    <section class="main">
      <div class="toolbar">
        <div class="tb-left">
          <button class="today-btn" @click="goToday">오늘</button>
          <button class="nav-btn" @click="move(-1)" aria-label="이전">‹</button>
          <button class="nav-btn" @click="move(1)" aria-label="다음">›</button>
          <span class="tb-title">{{ titleLabel }}</span>
        </div>
        <div class="tb-right">
          <div class="views">
            <button v-for="v in VIEWS" :key="v.key" :class="{ on: view === v.key && !searchMode }" @click="setView(v.key)">{{ v.label }}</button>
          </div>
          <div class="search" :class="{ active: searchMode }">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>
            <input v-model="searchInput" placeholder="일정 검색 (제목·장소·참석자·메모)" @keydown.enter="runSearch" />
            <button v-if="searchInput || searchMode" class="clear" @click="clearSearch" aria-label="검색 지우기">✕</button>
          </div>
        </div>
      </div>

      <div v-if="loading" class="state">
        <div class="spinner"></div><span>불러오는 중...</span>
      </div>

      <!-- 검색 결과 -->
      <div v-else-if="searchMode" class="list-view">
        <div class="list-head">
          <span><b>'{{ searchQuery }}'</b> 검색 결과 {{ searchResults.length }}건</span>
          <button class="link-btn" @click="clearSearch">검색 닫기</button>
        </div>
        <div v-if="searching" class="state"><div class="spinner"></div><span>검색 중...</span></div>
        <div v-else-if="!searchResults.length" class="state empty">일치하는 일정이 없습니다</div>
        <div v-else>
          <div v-for="g in groupByDate(searchResults)" :key="'s'+g.key" class="list-group">
            <div class="lg-date">{{ fmtDayLabel(g.key) }}</div>
            <div v-for="ev in g.items" :key="ev.uid" class="list-row" @click="openDetail(ev)">
              <div class="lr-time">
                <template v-if="ev.allDay">종일</template>
                <template v-else>{{ fmtTime(ev.startTime) }}<span>{{ fmtTime(ev.endTime) }}</span></template>
              </div>
              <div class="lr-bar" :style="{ background: ev.color }"></div>
              <div class="lr-body">
                <div class="lr-title">
                  <svg v-if="ev.private" class="lock" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>
                  <span v-html="highlight(ev.title)"></span>
                </div>
                <div class="lr-meta">{{ ev.calName }}<template v-if="ev.start !== ev.end"> · {{ shortDate(ev.start) }} ~ {{ shortDate(ev.end) }}</template><template v-if="ev.location"> · {{ ev.location }}</template></div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 월간 / 주간 -->
      <div v-else-if="view === 'month' || view === 'week'" class="grid-view" :class="'gv-' + view">
        <div class="wd-row">
          <div v-for="(w, i) in WEEKDAYS" :key="'wd'+i" class="wd" :class="{ sun: i===0, sat: i===6 }">
            {{ w }}<template v-if="view==='week' && weekRows[0]"> <b>{{ weekRows[0].days[i].day }}</b></template>
          </div>
        </div>
        <div class="weeks">
          <div v-for="wk in weekRows" :key="wk.key" class="week-row"
               :style="view==='week' ? { minHeight: (DAY_HEAD + Math.max(wk.laneCount, 6) * LANE_H + 24) + 'px' } : {}">
            <div class="day-cells">
              <div v-for="d in wk.days" :key="d.key" class="day-cell"
                   :class="{ other: d.other, today: d.key === todayKey, sun: d.wday === 0, sat: d.wday === 6 }"
                   @click="openNew(d.key)">
                <span v-if="view==='month'" class="day-num">{{ d.day }}</span>
                <button v-if="wk.hidden[d.idx]" class="more" @click.stop="showDay(d.key)">+{{ wk.hidden[d.idx] }}</button>
              </div>
            </div>
            <div v-for="s in wk.segs" :key="s.key" class="ev-bar"
                 :class="{ contL: s.contL, contR: s.contR, free: s.ev.status === 'free', virtual: s.ev.kind !== 'event' }"
                 :style="barStyle(s)"
                 :title="barTitle(s.ev)"
                 @click.stop="openDetail(s.ev)">
              <svg v-if="s.ev.private" class="lock" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>
              <span v-if="!s.ev.allDay && s.span === 1" class="bar-time">{{ s.ev.startTime }}</span>
              <span class="bar-text">{{ s.ev.title }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 목록 -->
      <div v-else class="list-view">
        <div v-if="!monthEvents.length" class="state empty">이 달에 등록된 일정이 없습니다</div>
        <div v-for="g in groupByDate(monthEvents)" :key="'l'+g.key" class="list-group">
          <div class="lg-date" :class="{ today: g.key === todayKey }">{{ fmtDayLabel(g.key) }}</div>
          <div v-for="ev in g.items" :key="ev.uid" class="list-row" @click="openDetail(ev)">
            <div class="lr-time">
              <template v-if="ev.allDay">종일</template>
              <template v-else>{{ fmtTime(ev.startTime) }}<span>{{ fmtTime(ev.endTime) }}</span></template>
            </div>
            <div class="lr-bar" :style="{ background: ev.color }"></div>
            <div class="lr-body">
              <div class="lr-title">
                <svg v-if="ev.private" class="lock" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>
                {{ ev.title }}
              </div>
              <div class="lr-meta">{{ ev.calName }}<template v-if="ev.start !== ev.end"> · {{ shortDate(ev.start) }} ~ {{ shortDate(ev.end) }}</template><template v-if="ev.location"> · {{ ev.location }}</template></div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ───────── 일정 상세 ───────── -->
    <div v-if="detail" class="overlay" @click.self="detail = null">
      <div class="modal detail">
        <div class="dt-cal"><i :style="{ background: detail.color }"></i>{{ detail.calName }}</div>
        <div class="dt-title">
          <svg v-if="detail.private" class="lock" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>
          {{ detail.title }}
        </div>
        <div class="dt-rows">
          <div class="dt-row"><span class="dk">일시</span><span>{{ rangeText(detail) }}</span></div>
          <div class="dt-row" v-if="detail.location"><span class="dk">장소</span><span>{{ detail.location }}</span></div>
          <div class="dt-row" v-if="detail.attendees"><span class="dk">참석자</span><span>{{ detail.attendees }}</span></div>
          <div class="dt-row" v-if="detail.createdByName"><span class="dk">작성자</span><span>{{ detail.createdByName }}</span></div>
          <div class="dt-row" v-if="detail.kind === 'event'">
            <span class="dk">상태</span>
            <span class="chips">
              <span class="chip" :class="detail.status === 'free' ? 'c-free' : 'c-busy'">{{ detail.status === 'free' ? '한가함' : '바쁨' }}</span>
              <span class="chip" :class="detail.private ? 'c-priv' : 'c-pub'">{{ detail.private ? '비공개' : '공개' }}</span>
            </span>
          </div>
          <div class="dt-row" v-if="detail.project"><span class="dk">프로젝트</span><span>{{ detail.project }}</span></div>
          <div class="dt-row memo" v-if="detail.memo"><span class="dk">메모</span><span>{{ detail.memo }}</span></div>
        </div>
        <p v-if="detail.kind !== 'event'" class="dt-hint">WBS 연동 일정은 WBS 보드에서 수정할 수 있습니다.</p>
        <p v-else-if="!canEditEvent(detail)" class="dt-hint">{{ detail.createdByName ? detail.createdByName + ' 님이 등록한 일정이에요. ' : '' }}삭제는 등록한 사람과 관리자·PM만 할 수 있어요.</p>
        <div class="modal-actions">
          <button v-if="detail.kind === 'event' && canEditEvent(detail)" class="btn btn-danger" @click="askDeleteEvent(detail)">삭제</button>
          <div style="flex:1"></div>
          <button class="btn btn-ghost" @click="detail = null">닫기</button>
          <button v-if="detail.kind === 'event' && canModifyEvent(detail)" class="btn btn-primary" @click="openEdit(detail)">수정</button>
        </div>
      </div>
    </div>

    <!-- ───────── 하루 일정 전체 보기 (+N) ───────── -->
    <div v-if="dayKey" class="overlay" @click.self="dayKey = ''">
      <div class="modal day-pop">
        <div class="modal-title">{{ fmtDayLabel(dayKey) }}</div>
        <div v-for="ev in eventsOnDay(dayKey)" :key="ev.uid" class="list-row" @click="dayKey=''; openDetail(ev)">
          <div class="lr-time">
            <template v-if="ev.allDay">종일</template>
            <template v-else>{{ fmtTime(ev.startTime) }}</template>
          </div>
          <div class="lr-bar" :style="{ background: ev.color }"></div>
          <div class="lr-body"><div class="lr-title">{{ ev.title }}</div><div class="lr-meta">{{ ev.calName }}</div></div>
        </div>
        <div class="modal-actions">
          <div style="flex:1"></div>
          <button class="btn btn-ghost" @click="dayKey = ''">닫기</button>
          <button class="btn btn-primary" @click="openNew(dayKey); dayKey = ''">이 날 일정쓰기</button>
        </div>
      </div>
    </div>

    <!-- ───────── 일정 등록 / 수정 ───────── -->
    <div v-if="formOpen" class="overlay" @click.self="closeForm">
      <div class="modal form">
        <div v-if="saving" class="busy"><div class="spinner"></div><span>저장 중...</span></div>
        <div class="modal-title">{{ form.id ? '일정 수정' : '새 일정' }}</div>

        <div class="field">
          <label>제목 *</label>
          <input v-model="form.title" placeholder="예: [출장] 고객사 방문" :class="{ error: errors.title }" @keydown.enter="saveEvent" />
          <span v-if="errors.title" class="err">{{ errors.title }}</span>
        </div>

        <div class="field">
          <label>캘린더</label>
          <select v-model="form.calendarId">
            <option v-for="c in calendars" :key="c.id" :value="c.id">{{ c.name }}</option>
          </select>
        </div>

        <div class="field">
          <div class="label-row">
            <label>일시</label>
            <label class="inline-check"><input type="checkbox" v-model="form.allDay" /> 종일</label>
          </div>
          <div class="when">
            <div class="when-row">
              <span class="when-lbl">시작</span>
              <input type="date" v-model="form.startDate" />
              <select v-if="!form.allDay" v-model="form.startTime">
                <option v-for="t in TIMES" :key="'s'+t" :value="t">{{ fmtTime(t) }}</option>
              </select>
            </div>
            <div class="when-row">
              <span class="when-lbl">종료</span>
              <input type="date" v-model="form.endDate" :class="{ error: errors.endDate }" />
              <select v-if="!form.allDay" v-model="form.endTime">
                <option v-for="t in TIMES" :key="'e'+t" :value="t">{{ fmtTime(t) }}</option>
              </select>
            </div>
          </div>
          <span v-if="errors.endDate" class="err">{{ errors.endDate }}</span>
        </div>

        <div class="row2">
          <div class="field">
            <label>장소</label>
            <input v-model="form.location" placeholder="예: 3층 회의실" />
          </div>
          <div class="field">
            <label>참석자</label>
            <input v-model="form.attendees" placeholder="예: 김PM, 이수연" />
          </div>
        </div>

        <div class="field">
          <label>메모</label>
          <textarea v-model="form.memo" rows="3" placeholder="공유할 내용을 적어주세요"></textarea>
        </div>

        <div class="row2">
          <div class="field">
            <label>상태</label>
            <div class="seg">
              <button :class="{ on: form.status === 'busy' }" @click="form.status = 'busy'">바쁨</button>
              <button :class="{ on: form.status === 'free' }" @click="form.status = 'free'">한가함</button>
            </div>
          </div>
          <div class="field">
            <label>공개 범위</label>
            <div class="seg">
              <button :class="{ on: form.visibility === 'public' }" @click="form.visibility = 'public'">공개</button>
              <button :class="{ on: form.visibility === 'private' }" @click="form.visibility = 'private'">비공개</button>
            </div>
          </div>
        </div>

        <div class="modal-actions">
          <div style="flex:1"></div>
          <button class="btn btn-ghost" @click="closeForm" :disabled="saving">취소</button>
          <button class="btn btn-primary" @click="saveEvent" :disabled="saving">저장</button>
        </div>
      </div>
    </div>

    <!-- ───────── 캘린더 추가 / 수정 ───────── -->
    <div v-if="calForm.open" class="overlay" @click.self="calForm.open = false">
      <div class="modal cal-form">
        <div class="modal-title">{{ calForm.id ? '캘린더 수정' : '캘린더 추가' }}</div>
        <div class="field">
          <label>이름 *</label>
          <input v-model="calForm.name" placeholder="예: [공유] 디자인팀 일정" @keydown.enter="saveCalendar" />
          <span v-if="calForm.error" class="err">{{ calForm.error }}</span>
        </div>
        <div class="field">
          <label>색상</label>
          <div class="palette">
            <button v-for="c in PALETTE" :key="c" class="swatch" :class="{ on: calForm.color === c }"
                    :style="{ background: c }" @click="calForm.color = c" :aria-label="c"></button>
          </div>
        </div>
        <div class="modal-actions">
          <div style="flex:1"></div>
          <button class="btn btn-ghost" @click="calForm.open = false">취소</button>
          <button class="btn btn-primary" @click="saveCalendar" :disabled="calForm.saving">{{ calForm.saving ? '저장 중...' : '저장' }}</button>
        </div>
      </div>
    </div>

    <confirm-modal
      :open="confirm.open" :title="confirm.title" :description="confirm.desc"
      confirm-text="삭제" variant="danger" :loading="confirm.loading"
      @confirm="doConfirm" @cancel="confirm.open = false" />
  </div>
</template>

<script>
import { api } from '../api/index.js'
import ConfirmModal from './ConfirmModal.vue'
import { groupColorMap, avatarColor, initials } from '../wbsKit.js'
import { auth, canEdit } from '../auth.js'

const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토']
const VIEWS = [{ key: 'month', label: '월간' }, { key: 'week', label: '주간' }, { key: 'list', label: '목록' }]
const VIRTUALS = [
  { id: 'v-deadline', name: '프로젝트 마감일', color: '#f59f00' },
  { id: 'v-tasks',    name: 'WBS 작업', color: '#3182f6' },
]
const PALETTE = ['#3182f6', '#f04452', '#00c73c', '#f59f00', '#8b5cf6', '#06b6d4', '#ec4899', '#64748b']
const TIMES = Array.from({ length: 48 }, (_, i) => `${String(Math.floor(i / 2)).padStart(2, '0')}:${i % 2 ? '30' : '00'}`)
const splitNames = s => String(s || '').split(/[,，/;·\n]+/).map(x => x.trim()).filter(x => x && x.length <= 20)
const DAY_HEAD = 36   // 날짜 숫자 영역 높이 (오늘 동그라미와 막대가 겹치지 않게)
const LANE_H = 24     // 일정 바 한 줄 높이
const STORE_KEY = 'wbs-cal-off'
const PEOPLE_KEY = 'wbs-cal-people'

// ── 로컬 날짜 헬퍼 (UTC 변환으로 하루 밀리는 문제 방지) ──
const pad = n => String(n).padStart(2, '0')
const keyOf = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
const parseKey = k => { const [y, m, d] = k.split('-').map(Number); return new Date(y, m - 1, d) }
const addDays = (d, n) => { const r = new Date(d); r.setDate(r.getDate() + n); return r }
const dayDiff = (a, b) => Math.round((parseKey(b) - parseKey(a)) / 86400000)
const startOfWeek = d => addDays(new Date(d.getFullYear(), d.getMonth(), d.getDate()), -d.getDay())

function emptyForm(dateKey, calendarId) {
  return {
    id: null, calendarId: calendarId || 'cal-basic', title: '',
    allDay: true, startDate: dateKey, startTime: '09:00', endDate: dateKey, endTime: '10:00',
    location: '', attendees: '', memo: '', status: 'busy', visibility: 'public',
  }
}

export default {
  name: 'TeamCalendar',
  components: { ConfirmModal },
  emits: ['toast'],
  data() {
    const now = new Date()
    // 기본값: 둘 다 켬 (WBS 작업은 '내 작업'만)
    let off = []
    try {
      const raw = localStorage.getItem(STORE_KEY)
      if (raw) off = JSON.parse(raw)
    } catch (e) { /* 저장소 접근 불가 시 기본값 */ }
    if (!Array.isArray(off)) off = []
    let peopleSel = [], peopleMode = 'me', peopleTeam = ''
    try {
      const ps = JSON.parse(localStorage.getItem(PEOPLE_KEY) || 'null')
      if (ps && Array.isArray(ps.sel)) { peopleSel = ps.sel; peopleMode = ps.mode || 'pick'; peopleTeam = ps.team || '' }
    } catch (e) { /* 저장소 접근 불가 */ }
    return {
      WEEKDAYS, VIEWS, VIRTUALS, PALETTE, TIMES, DAY_HEAD, LANE_H,
      view: 'month',
      cursor: new Date(now.getFullYear(), now.getMonth(), now.getDate()),
      miniYear: now.getFullYear(), miniMonth: now.getMonth(),
      todayKey: keyOf(now),
      offIds: off,
      peopleSel, peopleMode, peopleTeam, users: [], teams: [],
      openSec: { mine: true, wbs: true },
      loading: true,
      calendars: [], rawEvents: [], projects: [], tasks: [], tasksLoaded: false,
      fetchedRange: '',
      searchInput: '', searchQuery: '', searchMode: false, searching: false, searchRaw: [],
      detail: null, dayKey: '',
      formOpen: false, saving: false, form: emptyForm(keyOf(now)), errors: {},
      calForm: { open: false, id: null, name: '', color: PALETTE[0], error: '', saving: false },
      confirm: { open: false, title: '', desc: '', loading: false, action: null },
    }
  },
  computed: {
    cursorKey() { return keyOf(this.cursor) },
    calMap() { const m = {}; this.calendars.forEach(c => { m[c.id] = c }); return m },
    gridStart() {
      const first = new Date(this.cursor.getFullYear(), this.cursor.getMonth(), 1)
      return addDays(first, -first.getDay())
    },
    gridEnd() {
      const last = new Date(this.cursor.getFullYear(), this.cursor.getMonth() + 1, 0)
      return addDays(last, 6 - last.getDay())
    },
    titleLabel() {
      if (this.searchMode) return '일정 검색'
      const y = this.cursor.getFullYear(), m = this.cursor.getMonth() + 1
      if (this.view === 'week') {
        const s = startOfWeek(this.cursor), e = addDays(s, 6)
        return `${s.getFullYear()}.${pad(s.getMonth() + 1)}.${pad(s.getDate())} – ${pad(e.getMonth() + 1)}.${pad(e.getDate())}`
      }
      return `${y}.${pad(m)}`
    },
    // 화면에 그릴 모든 일정 (실제 일정 + WBS 연동), 체크 해제된 캘린더는 제외
    allEvents() {
      const out = []
      this.rawEvents.forEach(e => {
        const cal = this.calMap[e.calendarId] || { name: '(삭제된 캘린더)', color: '#8b95a1' }
        out.push(this.decorate(e, cal))
      })
      this.projects.forEach(p => {
        if (!p.endDate) return
        out.push({
          uid: 'pd-' + p.id, kind: 'deadline', calendarId: 'v-deadline', calName: '프로젝트 마감일',
          color: '#f59f00', title: `[마감] ${p.name}`, start: p.endDate, end: p.endDate,
          allDay: true, startTime: '', endTime: '', location: '', attendees: p.pm ? `등록자 ${p.pm}` : '',
          memo: p.description || '', status: 'busy', private: false, project: p.name,
        })
      })
      // WBS 화면과 같은 색: 프로젝트 안에서 항목(그룹)별 색
      const byProject = {}
      this.tasks.forEach(t => { (byProject[t.projectId || t.projectName] = byProject[t.projectId || t.projectName] || []).push(t) })
      const colorOf = {}
      Object.values(byProject).forEach(list => {
        const m = groupColorMap(list)
        list.forEach(t => { colorOf[t.id] = m[t.group || '미분류'] })
      })
      const showWho = this.peopleMode !== 'me'
      this.tasks.forEach(t => {
        const s = t.startDate || t.endDate, e = t.endDate || t.startDate
        if (!s || !this.taskShown(t)) return
        const who = splitNames(t.assignee)
        out.push({
          uid: 'tk-' + t.id, kind: 'task', calendarId: 'v-tasks', calName: 'WBS 작업',
          color: colorOf[t.id] || '#8b95a1', title: (showWho && who.length ? `[${who.join(', ')}] ` : '') + t.task, start: s <= e ? s : e, end: s <= e ? e : s,
          allDay: true, startTime: '', endTime: '', location: '', attendees: t.assignee || '',
          memo: t.note || '', status: 'busy', private: false, project: t.projectName,
        })
      })
      return out
    },
    visibleEvents() { return this.allEvents.filter(e => !this.offIds.includes(e.calendarId)) },
    weekRows() {
      const starts = []
      if (this.view === 'week') starts.push(startOfWeek(this.cursor))
      else for (let d = new Date(this.gridStart); d <= this.gridEnd; d = addDays(d, 7)) starts.push(new Date(d))
      const maxLanes = this.view === 'week' ? 30 : 3
      const month = this.cursor.getMonth()
      return starts.map(ws => {
        const wsKey = keyOf(ws), weKey = keyOf(addDays(ws, 6))
        const days = Array.from({ length: 7 }, (_, i) => {
          const d = addDays(ws, i)
          return { key: keyOf(d), day: d.getDate(), idx: i, wday: d.getDay(), other: this.view === 'month' && d.getMonth() !== month }
        })
        const items = this.visibleEvents
          .filter(e => e.start <= weKey && e.end >= wsKey)
          .map(e => ({ ev: e, s: Math.max(0, dayDiff(wsKey, e.start)), en: Math.min(6, dayDiff(wsKey, e.end)) }))
          .sort((a, b) => a.s - b.s || (b.en - b.s) - (a.en - a.s) || (a.ev.allDay === b.ev.allDay ? 0 : a.ev.allDay ? -1 : 1) || (a.ev.startTime || '').localeCompare(b.ev.startTime || ''))
        const laneEnd = []
        const segs = items.map(x => {
          let l = 0
          while (laneEnd[l] !== undefined && laneEnd[l] >= x.s) l++
          laneEnd[l] = x.en
          return { key: x.ev.uid + '@' + wsKey, ev: x.ev, start: x.s, span: x.en - x.s + 1, lane: l, contL: x.ev.start < wsKey, contR: x.ev.end > weKey }
        })
        const hidden = Array(7).fill(0)
        segs.forEach(sg => { if (sg.lane >= maxLanes) for (let i = sg.start; i < sg.start + sg.span; i++) hidden[i]++ })
        return { key: wsKey, days, segs: segs.filter(s => s.lane < maxLanes), hidden, laneCount: Math.min(laneEnd.length, maxLanes) }
      })
    },
    monthEvents() {
      const y = this.cursor.getFullYear(), m = this.cursor.getMonth()
      const ms = keyOf(new Date(y, m, 1)), me = keyOf(new Date(y, m + 1, 0))
      return this.visibleEvents.filter(e => e.start <= me && e.end >= ms)
    },
    searchResults() {
      const q = this.searchQuery.toLowerCase()
      const fromServer = this.searchRaw.map(e => this.decorate(e, this.calMap[e.calendarId] || { name: '(삭제된 캘린더)', color: '#8b95a1' }))
      const fromWbs = this.allEvents.filter(e => e.kind !== 'event' && !this.offIds.includes(e.calendarId) &&
        [e.title, e.memo, e.attendees].some(v => (v || '').toLowerCase().includes(q)))
      return [...fromServer, ...fromWbs].sort((a, b) => a.start.localeCompare(b.start))
    },
    miniCells() {
      const first = new Date(this.miniYear, this.miniMonth, 1)
      const start = addDays(first, -first.getDay())
      return Array.from({ length: 42 }, (_, i) => {
        const d = addDays(start, i)
        return { key: keyOf(d), day: d.getDate(), wday: d.getDay(), inMonth: d.getMonth() === this.miniMonth }
      })
    },
    // WBS 작업 담당자 목록 (나를 맨 위로)
    me() { return auth.user ? auth.user.name : '' },
    editor() { return canEdit() },
    people() {
      const cnt = {}
      this.tasks.forEach(t => splitNames(t.assignee).forEach(n => { cnt[n] = (cnt[n] || 0) + 1 }))
      return Object.keys(cnt).map(name => ({ name, count: cnt[name] }))
        .sort((a, b) => (b.name === this.me) - (a.name === this.me) || a.name.localeCompare(b.name, 'ko'))
    },
    // 팀을 고르면 그 팀 사람만 목록에
    listedPeople() {
      if (this.peopleMode !== 'team') return this.people
      const members = this.teamMembers(this.peopleTeam)
      return this.people.filter(p => members.includes(p.name))
    },
    activePeople() {
      if (this.peopleMode === 'all') return null
      if (this.peopleMode === 'team') return this.teamMembers(this.peopleTeam)
      if (this.peopleMode === 'me') return this.me ? [this.me] : null
      return this.peopleSel
    },
    miniHas() {
      const set = new Set()
      this.visibleEvents.forEach(e => {
        const n = Math.min(dayDiff(e.start, e.end), 62)
        for (let i = 0; i <= n; i++) set.add(keyOf(addDays(parseKey(e.start), i)))
      })
      return set
    },
  },
  watch: {
    cursor() {
      this.miniYear = this.cursor.getFullYear()
      this.miniMonth = this.cursor.getMonth()
      this.loadEvents()
    },
  },
  async mounted() {
    // 팀 필터용: 가입자와 팀 목록
    Promise.all([api.getUsers(), api.getTeams()])
      .then(([u, t]) => { this.users = u; this.teams = t })
      .catch(() => { /* 없으면 팀 칩만 안 보임 */ })
    await this.loadAll()
  },
  methods: {
    pad,
    // ── 데이터 ──
    async loadAll() {
      this.loading = true
      try {
        const [cals, projects] = await Promise.all([api.getCalendars(), api.getProjects()])
        this.calendars = cals
        this.projects = projects
        await this.loadEvents(true)
        if (!this.offIds.includes('v-tasks')) await this.loadTasks()
      } catch (e) {
        console.error(e)
        this.$emit('toast', { msg: '캘린더를 불러오지 못했습니다: ' + e.message, type: 'err' })
      } finally {
        this.loading = false
      }
    },
    async loadEvents(force) {
      const from = keyOf(this.gridStart), to = keyOf(this.gridEnd)
      const rk = from + '~' + to
      if (!force && rk === this.fetchedRange) return
      try {
        this.rawEvents = await api.getEvents({ from, to })
        this.fetchedRange = rk
      } catch (e) { console.error(e) }
    },
    async loadTasks() {
      if (this.tasksLoaded) return
      try {
        const lists = await Promise.all(this.projects.map(p =>
          api.getTasks(p.id).then(ts => ts.map(t => ({ ...t, projectName: p.name }))).catch(() => [])))
        this.tasks = lists.flat()
        this.tasksLoaded = true
      } catch (e) { console.error(e) }
    },
    decorate(e, cal) {
      return {
        uid: 'ev-' + e.id, kind: 'event', id: e.id, calendarId: e.calendarId, calName: cal.name, color: cal.color,
        title: e.title, start: e.startDate, end: e.endDate || e.startDate, allDay: e.allDay,
        startTime: e.startTime, endTime: e.endTime, location: e.location, attendees: e.attendees,
        memo: e.memo, status: e.status, private: e.visibility === 'private', raw: e,
        createdBy: e.createdBy || '', createdByName: e.createdByName || '', masked: !!e.masked,
      }
    },
    // ── 캘린더 표시 토글 ──
    isOn(id) { return !this.offIds.includes(id) },
    toggleCal(id) {
      this.offIds = this.isOn(id) ? [...this.offIds, id] : this.offIds.filter(x => x !== id)
      try { localStorage.setItem(STORE_KEY, JSON.stringify(this.offIds)) } catch (e) { /* 저장 불가 환경 무시 */ }
      if (id === 'v-tasks' && this.isOn(id)) this.loadTasks()
    },
    checkStyle(color, on) {
      return on ? { background: color, borderColor: color } : { background: 'transparent', borderColor: color }
    },
    // ── 이동 ──
    setView(v) { this.view = v; this.searchMode = false },
    goToday() { const n = new Date(); this.cursor = new Date(n.getFullYear(), n.getMonth(), n.getDate()); this.searchMode = false },
    move(dir) {
      const c = this.cursor
      if (this.view === 'week') this.cursor = addDays(c, dir * 7)
      else this.cursor = new Date(c.getFullYear(), c.getMonth() + dir, 1)
    },
    jumpTo(key) { this.cursor = parseKey(key); this.searchMode = false },
    miniMove(dir) {
      const d = new Date(this.miniYear, this.miniMonth + dir, 1)
      this.miniYear = d.getFullYear(); this.miniMonth = d.getMonth()
    },
    // ── 검색 ──
    async runSearch() {
      const q = this.searchInput.trim()
      if (!q) { this.clearSearch(); return }
      this.searchQuery = q
      this.searchMode = true
      this.searching = true
      try { this.searchRaw = await api.getEvents({ q }) }
      catch (e) { this.searchRaw = []; this.$emit('toast', { msg: '검색 실패: ' + e.message, type: 'err' }) }
      finally { this.searching = false }
    },
    clearSearch() { this.searchInput = ''; this.searchQuery = ''; this.searchMode = false; this.searchRaw = [] },
    highlight(text) {
      const esc = String(text || '').replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]))
      const q = this.searchQuery.replace(/[&<>"']/g, '').replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
      return q ? esc.replace(new RegExp(q, 'gi'), m => `<mark>${m}</mark>`) : esc
    },
    // ── 표시 헬퍼 ──
    groupByDate(list) {
      const map = {}
      list.forEach(e => { (map[e.start] = map[e.start] || []).push(e) })
      return Object.keys(map).sort().map(k => ({
        key: k,
        items: map[k].sort((a, b) => (a.allDay === b.allDay ? 0 : a.allDay ? -1 : 1) || (a.startTime || '').localeCompare(b.startTime || '')),
      }))
    },
    eventsOnDay(key) {
      return this.visibleEvents.filter(e => e.start <= key && e.end >= key)
        .sort((a, b) => (a.allDay === b.allDay ? 0 : a.allDay ? -1 : 1) || (a.startTime || '').localeCompare(b.startTime || ''))
    },
    showDay(key) { this.dayKey = key },
    barStyle(s) {
      // 주간 뷰는 날짜 숫자가 헤더에 있으므로 위 여백을 작게
      const head = this.view === 'week' ? 10 : DAY_HEAD
      const top = head + s.lane * LANE_H
      return {
        top: top + 'px',
        left: `calc(${(s.start / 7) * 100}% + 3px)`,
        width: `calc(${(s.span / 7) * 100}% - 6px)`,
        '--c': s.ev.color,
      }
    },
    barTitle(ev) { return `${ev.title}\n${this.rangeText(ev)}` },
    fmtTime(t) {
      if (!t) return ''
      const [h, m] = t.split(':').map(Number)
      return `${h < 12 ? '오전' : '오후'} ${h % 12 || 12}:${pad(m)}`
    },
    fmtDayLabel(key) {
      const d = parseKey(key)
      return `${d.getMonth() + 1}월 ${d.getDate()}일 (${WEEKDAYS[d.getDay()]})`
    },
    shortDate(key) { const d = parseKey(key); return `${d.getMonth() + 1}/${d.getDate()}` },
    rangeText(ev) {
      const s = parseKey(ev.start), e = parseKey(ev.end)
      const ds = `${s.getFullYear()}.${pad(s.getMonth() + 1)}.${pad(s.getDate())} (${WEEKDAYS[s.getDay()]})`
      const de = `${e.getFullYear()}.${pad(e.getMonth() + 1)}.${pad(e.getDate())} (${WEEKDAYS[e.getDay()]})`
      if (ev.allDay) return ev.start === ev.end ? `${ds} 종일` : `${ds} ~ ${de}`
      return ev.start === ev.end
        ? `${ds} ${this.fmtTime(ev.startTime)} ~ ${this.fmtTime(ev.endTime)}`
        : `${ds} ${this.fmtTime(ev.startTime)} ~ ${de} ${this.fmtTime(ev.endTime)}`
    },
    // ── 상세 / 등록 / 수정 ──
    openDetail(ev) { this.detail = ev },
    openNew(dateKey) {
      const key = dateKey || this.cursorKey
      const firstOn = this.calendars.find(c => this.isOn(c.id))
      this.form = emptyForm(key, firstOn ? firstOn.id : 'cal-basic')
      this.errors = {}
      this.formOpen = true
    },
    openEdit(ev) {
      const r = ev.raw
      this.form = {
        id: r.id, calendarId: r.calendarId, title: r.title, allDay: r.allDay,
        startDate: r.startDate, startTime: r.startTime || '09:00',
        endDate: r.endDate || r.startDate, endTime: r.endTime || '10:00',
        location: r.location, attendees: r.attendees, memo: r.memo,
        status: r.status || 'busy', visibility: r.visibility || 'public',
      }
      this.errors = {}
      this.detail = null
      this.formOpen = true
    },
    closeForm() { if (!this.saving) this.formOpen = false },
    validate() {
      const f = this.form, e = {}
      if (!f.title.trim()) e.title = '제목을 입력하세요'
      if (!f.startDate) e.endDate = '시작일을 선택하세요'
      else if (!f.endDate || f.endDate < f.startDate) e.endDate = '종료일이 시작일보다 빠릅니다'
      else if (!f.allDay && f.startDate === f.endDate && f.endTime <= f.startTime) e.endDate = '종료 시간이 시작 시간보다 빨라요'
      this.errors = e
      return !Object.keys(e).length
    },
    async saveEvent() {
      if (this.saving || !this.validate()) return
      this.saving = true
      const body = { ...this.form, title: this.form.title.trim() }
      try {
        if (body.id) await api.updateEvent(body.id, body)
        else await api.createEvent(body)
        this.formOpen = false
        await this.loadEvents(true)
        if (this.searchMode) await this.runSearch()
        this.$emit('toast', { msg: body.id ? '일정이 수정되었습니다' : '일정이 등록되었습니다', type: 'ok' })
      } catch (e) {
        this.$emit('toast', { msg: '저장 실패: ' + e.message, type: 'err' })
      } finally {
        this.saving = false
      }
    },
    askDeleteEvent(ev) {
      this.openConfirm('일정 삭제', `<b>${this.esc(ev.title)}</b> 일정을 삭제하시겠습니까?`, async () => {
        await api.deleteEvent(ev.id)
        this.detail = null
        await this.loadEvents(true)
        if (this.searchMode) await this.runSearch()
        this.$emit('toast', { msg: '일정이 삭제되었습니다', type: 'info' })
      })
    },
    // ── 캘린더 관리 ──
    newCalendar() { this.calForm = { open: true, id: null, name: '', color: PALETTE[1], error: '', saving: false } },
    editCalendar(c) { this.calForm = { open: true, id: c.id, name: c.name, color: c.color, error: '', saving: false } },
    async saveCalendar() {
      const f = this.calForm
      if (!f.name.trim()) { f.error = '이름을 입력하세요'; return }
      f.saving = true
      try {
        if (f.id) await api.updateCalendar(f.id, { name: f.name.trim(), color: f.color })
        else await api.createCalendar({ name: f.name.trim(), color: f.color })
        this.calendars = await api.getCalendars()
        f.open = false
        this.$emit('toast', { msg: f.id ? '캘린더가 수정되었습니다' : '캘린더가 추가되었습니다', type: 'ok' })
      } catch (e) {
        f.error = '저장 실패: ' + e.message
      } finally {
        f.saving = false
      }
    },
    askDeleteCalendar(c) {
      this.openConfirm('캘린더 삭제', `<b>${this.esc(c.name)}</b> 캘린더와<br>안에 등록된 일정이 모두 삭제됩니다.`, async () => {
        await api.deleteCalendar(c.id)
        this.calendars = await api.getCalendars()
        await this.loadEvents(true)
        this.$emit('toast', { msg: '캘린더가 삭제되었습니다', type: 'info' })
      })
    },
    // ── WBS 작업: 사람 필터 ──
    taskShown(t) {
      const sel = this.activePeople
      if (!sel) return true
      return splitNames(t.assignee).some(n => sel.includes(n))
    },
    isPersonOn(name) {
      const sel = this.activePeople
      return !sel || sel.includes(name)
    },
    togglePerson(name) {
      const cur = this.activePeople ? [...this.activePeople] : this.people.map(p => p.name)
      const next = cur.includes(name) ? cur.filter(n => n !== name) : [...cur, name]
      this.peopleSel = next
      this.peopleMode = 'pick'
      this.savePeople()
    },
    teamMembers(tid) { return this.users.filter(u => u.teamId === tid).map(u => u.name) },
    pickTeam(tid) {
      if (this.peopleMode === 'team' && this.peopleTeam === tid) { this.setPeopleMode('me'); return }
      this.peopleMode = 'team'
      this.peopleTeam = tid
      this.peopleSel = []
      this.savePeople()
    },
    setPeopleMode(mode) {
      this.peopleTeam = ''
      this.peopleMode = mode
      this.peopleSel = []
      this.savePeople()
    },
    savePeople() {
      try { localStorage.setItem(PEOPLE_KEY, JSON.stringify({ mode: this.peopleMode, sel: this.peopleSel, team: this.peopleTeam })) } catch (e) { /* 무시 */ }
    },
    avatarColor, initials,
    // 삭제: 등록한 사람·관리자·PM
    canEditEvent(ev) { return this.editor || (!!auth.user && ev.createdBy === auth.user.id) },
    // 수정: 누구나 (남의 비공개 일정만 제외)
    canModifyEvent(ev) { return !!auth.user && (!ev.private || this.canEditEvent(ev)) },
    // ── 확인 모달 ──
    openConfirm(title, desc, action) { this.confirm = { open: true, title, desc, loading: false, action } },
    async doConfirm() {
      if (!this.confirm.action) { this.confirm.open = false; return }
      this.confirm.loading = true
      try { await this.confirm.action() }
      catch (e) { this.$emit('toast', { msg: '삭제 실패: ' + e.message, type: 'err' }) }
      finally { this.confirm = { open: false, title: '', desc: '', loading: false, action: null } }
    },
    esc(s) { return String(s || '').replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m])) },
  },
}
</script>

<style scoped>
.cal-page {
  display: flex; gap: 20px;
  height: calc(100vh - 60px);
  padding: 24px 3% 24px;
  box-sizing: border-box;
  background: linear-gradient(180deg, color-mix(in srgb, var(--primary) 9%, var(--bg)) 0, var(--bg) 220px) no-repeat;
  --line: color-mix(in srgb, var(--text) 8%, transparent);
  --soft: color-mix(in srgb, var(--text) 4%, transparent);
  --card-shadow: 0 1px 2px rgba(15,23,42,.04), 0 10px 30px rgba(15,23,42,.06);
  font-family: 'Pretendard Variable', Pretendard, 'Noto Sans KR', -apple-system, sans-serif;
}

/* ── 사이드바 ── */
.side { width: 236px; flex-shrink: 0; display: flex; flex-direction: column; gap: 14px; overflow-y: auto; padding: 2px 4px 12px; margin: -2px -4px 0 }
.side > * { flex-shrink: 0 }
.write-btn {
  display: flex; align-items: center; justify-content: center; gap: 7px;
  width: 100%; height: 44px; padding: 0 12px; border: none; border-radius: 12px; box-shadow: 0 6px 16px color-mix(in srgb, var(--primary) 30%, transparent);
  background: var(--primary); color: #fff; font-family: inherit;
  font-size: 15px; font-weight: 700; cursor: pointer; transition: background .15s;
}
.write-btn:hover { background: var(--primary-hover) }

.mini { background: var(--bg2); border-radius: 16px; padding: 14px 12px 10px; box-shadow: var(--card-shadow) }
.mini-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; padding: 0 2px }
.mini-title { font-size: 15px; font-weight: 800; color: var(--text) }
.mini-nav { display: flex; gap: 2px }
.mini-nav button {
  width: 24px; height: 24px; border: none; border-radius: 6px; background: transparent;
  color: var(--text-sub); font-size: 16px; cursor: pointer; font-family: inherit;
}
.mini-nav button:hover { background: var(--bg3) }
.mini-grid { display: grid; grid-template-columns: repeat(7, 1fr); row-gap: 2px }
.mini-wd { text-align: center; font-size: 11px; font-weight: 600; color: var(--muted); padding: 4px 0 }
.mini-wd.sun { color: var(--red) } .mini-wd.sat { color: var(--primary) }
.mini-day {
  position: relative; height: 28px; border: none; background: transparent; border-radius: 50%;
  font-size: 12px; font-weight: 500; color: var(--text); cursor: pointer; font-family: inherit;
  display: flex; align-items: center; justify-content: center;
}
.mini-day:hover { background: var(--bg3) }
.mini-day.sun { color: var(--red) } .mini-day.sat { color: var(--primary) }
.mini-day.other { opacity: .35 }
.mini-day.selected { background: color-mix(in srgb, var(--primary) 12%, transparent); color: var(--primary); font-weight: 700 }
.mini-day.today { background: var(--text); color: var(--bg2); font-weight: 700 }
.mini-dot { position: absolute; bottom: 2px; left: 50%; width: 4px; height: 4px; margin-left: -2px; border-radius: 50%; background: var(--primary) }
.mini-day.today .mini-dot { background: var(--bg2) }

.cal-section { background: var(--bg2); border-radius: 16px; padding: 6px 6px 8px; box-shadow: var(--card-shadow) }
.sec-head {
  display: flex; align-items: center; justify-content: space-between; width: 100%;
  border: none; background: transparent; cursor: pointer; font-family: inherit;
  padding: 8px 8px; font-size: 13px; font-weight: 700; color: var(--text-sub);
}
.sec-head svg { transition: transform .15s; color: var(--muted) }
.sec-head svg.rot { transform: rotate(-90deg) }
.cal-list { display: flex; flex-direction: column }
.cal-item { display: flex; align-items: center; justify-content: space-between; border-radius: 8px; padding: 0 4px 0 0 }
.cal-item:hover { background: var(--bg3) }
.cal-check { display: flex; align-items: center; gap: 9px; flex: 1; min-width: 0; padding: 8px; cursor: pointer }
.cal-check input { display: none }
.chk {
  width: 18px; height: 18px; border-radius: 50%; border: 2px solid; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center; transition: background .12s;
}
.cal-name { font-size: 13.5px; font-weight: 500; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.cal-actions { display: none; gap: 2px }
.cal-item:hover .cal-actions { display: flex }
.cal-actions button {
  width: 24px; height: 24px; border: none; background: transparent; border-radius: 6px;
  color: var(--muted); cursor: pointer; display: flex; align-items: center; justify-content: center;
}
.cal-actions button:hover { background: var(--bg4); color: var(--text) }
.add-cal {
  margin: 4px 4px 0; padding: 8px; border: 1px dashed var(--border2); border-radius: 8px;
  background: transparent; color: var(--text-sub); font-size: 13px; font-weight: 600;
  cursor: pointer; font-family: inherit;
}
.add-cal:hover { border-color: var(--primary); color: var(--primary); background: var(--primary-dim) }
.side-hint { font-size: 11.5px; color: var(--muted); line-height: 1.5; padding: 6px 8px 0; margin: 0; word-break: keep-all }

/* ── 메인 ── */
.main {
  flex: 1; min-width: 0; display: flex; flex-direction: column;
  background: var(--bg2); border-radius: 18px; overflow: hidden; box-shadow: var(--card-shadow);
}
.toolbar {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  padding: 16px 20px; border-bottom: 1px solid var(--line); flex-shrink: 0;
}
.tb-left, .tb-right { display: flex; align-items: center; gap: 8px }
.today-btn {
  height: 34px; padding: 0 14px; border: none; border-radius: 10px; background: var(--soft);
  font-size: 13px; font-weight: 600; color: var(--text); cursor: pointer; font-family: inherit;
}
.today-btn:hover { background: var(--line) }
.nav-btn {
  width: 32px; height: 32px; border: none; border-radius: 8px; background: transparent;
  font-size: 20px; color: var(--text-sub); cursor: pointer; font-family: inherit;
}
.nav-btn:hover { background: var(--soft); color: var(--text) }
.tb-title { font-size: 22px; font-weight: 800; color: var(--text); letter-spacing: -.03em; margin-left: 6px; white-space: nowrap }

.views { display: flex; background: var(--soft); border-radius: 10px; padding: 3px; flex-shrink: 0 }
.views button {
  padding: 6px 14px; border: none; border-radius: 8px; background: transparent; white-space: nowrap;
  font-size: 13px; font-weight: 600; color: var(--text-sub); cursor: pointer; font-family: inherit;
}
.views button.on { background: var(--bg2); color: var(--text); box-shadow: 0 1px 3px rgba(15,23,42,.12) }
.search {
  display: flex; align-items: center; gap: 7px; width: 260px;
  height: 34px; padding: 0 11px; box-sizing: border-box; border: 1px solid transparent; border-radius: 10px; background: var(--soft);
  color: var(--muted); transition: border-color .15s, background .15s;
}
.search:focus-within, .search.active { border-color: color-mix(in srgb, var(--primary) 50%, transparent); background: var(--bg2) }
.search input { flex: 1; min-width: 0; border: none; outline: none; background: transparent; font-size: 13px; color: var(--text); font-family: inherit }
.search .clear { border: none; background: transparent; color: var(--muted); cursor: pointer; font-size: 12px }

.state { display: flex; align-items: center; justify-content: center; gap: 10px; padding: 70px 20px; color: var(--text-sub); font-size: 14px }
.state.empty { color: var(--muted) }
.spinner { width: 22px; height: 22px; border: 2px solid var(--bg4); border-top-color: var(--primary); border-radius: 50%; animation: spin .8s linear infinite }
@keyframes spin { to { transform: rotate(360deg) } }

/* ── 월간 / 주간 그리드 ── */
.grid-view { flex: 1; display: flex; flex-direction: column; min-height: 0 }
.wd-row { display: grid; grid-template-columns: repeat(7, 1fr); border-bottom: 1px solid var(--line); flex-shrink: 0 }
.wd { padding: 10px 12px; font-size: 12.5px; font-weight: 600; color: var(--muted) }
.wd b { font-size: 15px; font-weight: 800; color: var(--text); margin-left: 4px }
.wd.sun, .wd.sun b { color: #e5484d }
.wd.sat, .wd.sat b { color: var(--primary) }
.weeks { flex: 1; display: flex; flex-direction: column; overflow-y: auto }
.week-row { position: relative; flex: 1; min-height: 132px; border-bottom: 1px solid var(--line) }
.week-row:last-child { border-bottom: none }
.day-cells { position: absolute; inset: 0; display: grid; grid-template-columns: repeat(7, 1fr) }
.day-cell { position: relative; border-right: 1px solid var(--line); padding: 7px 9px; cursor: pointer; transition: background .1s }
.day-cell.sun, .day-cell.sat { background: color-mix(in srgb, var(--text) 2%, transparent) }
.day-cell:last-child { border-right: none }
.day-cell:hover { background: color-mix(in srgb, var(--primary) 4%, transparent) }
.day-cell.other { background: color-mix(in srgb, var(--text) 2.5%, transparent) }
.day-cell.other .day-num { opacity: .35 }
.day-num { font-size: 13px; font-weight: 600; color: var(--text); font-variant-numeric: tabular-nums }
.day-cell.sun .day-num { color: #e5484d }
.day-cell.sat .day-num { color: var(--primary) }
.day-cell.today .day-num {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 24px; height: 24px; padding: 0 5px; margin: -2px 0 0 -4px; border-radius: 12px; box-sizing: border-box;
  background: var(--text); color: var(--bg2) !important;
}
.gv-week .day-cell.today { background: color-mix(in srgb, var(--primary) 5%, transparent) }
.more {
  position: absolute; left: 6px; bottom: 4px; padding: 1px 6px; border: none; border-radius: 5px;
  background: transparent; font-size: 11.5px; font-weight: 700; color: var(--text-sub);
  cursor: pointer; font-family: inherit;
}
.more:hover { background: var(--soft); color: var(--text) }

.ev-bar {
  --c: var(--primary);
  position: absolute; height: 21px; border-radius: 6px; padding: 0 8px 0 7px; box-sizing: border-box;
  display: flex; align-items: center; gap: 4px; overflow: hidden;
  background: color-mix(in srgb, var(--c) 16%, var(--bg2));
  box-shadow: inset 3px 0 0 var(--c);
  color: color-mix(in srgb, var(--c) 50%, var(--text)); font-size: 12px; font-weight: 600; white-space: nowrap;
  cursor: pointer; z-index: 1; transition: background .12s;
}
.ev-bar:hover { background: color-mix(in srgb, var(--c) 26%, var(--bg2)) }
.ev-bar.contL { box-shadow: none }
.ev-bar.contL { border-top-left-radius: 0; border-bottom-left-radius: 0 }
.ev-bar.contR { border-top-right-radius: 0; border-bottom-right-radius: 0 }
.ev-bar.free { opacity: .55 }
.ev-bar.virtual { border-radius: 99px; box-shadow: none; padding-left: 9px }
.bar-time { font-weight: 700; opacity: .9 }
.bar-text { overflow: hidden; text-overflow: ellipsis }
.lock { flex-shrink: 0 }

/* ── 목록 / 검색 ── */
.list-view { flex: 1; overflow-y: auto; padding: 8px 20px 24px }
.list-head {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 2px 12px; font-size: 14px; color: var(--text-sub);
}
.list-head b { color: var(--text) }
.link-btn { border: none; background: transparent; color: var(--primary); font-weight: 600; font-size: 13px; cursor: pointer; font-family: inherit }
.list-group { margin-top: 12px }
.lg-date { font-size: 13px; font-weight: 700; color: var(--text-sub); padding: 6px 2px }
.lg-date.today { color: var(--primary) }
.list-row {
  display: flex; align-items: stretch; gap: 12px; padding: 12px 14px;
  border: 1px solid var(--line); border-radius: 12px; margin-bottom: 6px;
  cursor: pointer; transition: border-color .12s, background .12s;
}
.list-row:hover { border-color: color-mix(in srgb, var(--primary) 40%, transparent); background: color-mix(in srgb, var(--primary) 4%, transparent) }
.lr-time { width: 64px; flex-shrink: 0; font-size: 13px; font-weight: 600; color: var(--text); line-height: 1.5 }
.lr-time span { display: block; color: var(--muted); font-weight: 500 }
.lr-bar { width: 3px; border-radius: 2px; flex-shrink: 0 }
.lr-body { flex: 1; min-width: 0 }
.lr-title { display: flex; align-items: center; gap: 5px; font-size: 14px; font-weight: 600; color: var(--text) }
.lr-title :deep(mark) { background: none; color: var(--primary); font-weight: 800 }
.lr-meta { font-size: 12px; color: var(--muted); margin-top: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis }

/* ── 모달 공통 ── */
.overlay {
  position: fixed; inset: 0; z-index: 400; padding: 20px;
  background: rgba(15, 23, 42, .45); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
}
.modal {
  position: relative; background: var(--bg2); border: 1px solid var(--border);
  border-radius: 18px; padding: 24px 26px; width: 520px; max-width: 100%; box-sizing: border-box;
  max-height: 90vh; overflow-y: auto; box-shadow: var(--shadow-lg);
}
.modal-title { font-size: 17px; font-weight: 800; color: var(--text); margin-bottom: 18px; letter-spacing: -.02em }
.modal-actions { display: flex; align-items: center; gap: 8px; margin-top: 20px }
.btn {
  padding: 10px 18px; border-radius: 9px; border: none; font-family: inherit;
  font-size: 14px; font-weight: 600; cursor: pointer; transition: all .15s;
}
.btn:disabled { opacity: .5; cursor: not-allowed }
.btn-primary { background: var(--primary); color: #fff }
.btn-primary:not(:disabled):hover { background: var(--primary-hover) }
.btn-ghost { background: var(--bg2); color: var(--text-sub); border: 1px solid var(--border2) }
.btn-ghost:not(:disabled):hover { background: var(--bg3); color: var(--text) }
.btn-danger { background: var(--bg2); color: var(--red); border: 1px solid var(--red-dim) }
.btn-danger:hover { background: var(--red-dim) }

/* WBS 작업 사람 필터 */
.people-box { margin: 6px 0 4px; padding: 12px; background: var(--soft); border-radius: 12px; display: flex; flex-direction: column; gap: 10px }
.pb-label { font-size: 12.5px; font-weight: 700; color: var(--text-sub) }

.team-chips { display: flex; flex-wrap: wrap; gap: 5px }
.team-chips button { padding: 4px 10px; border-radius: 99px; border: 1px solid var(--border2); background: var(--bg2); font-size: 12.5px; font-weight: 600; color: var(--text-sub); cursor: pointer; font-family: inherit }
.team-chips button:hover { color: var(--text) }
.team-chips button.on { background: var(--text); border-color: var(--text); color: var(--bg2) }
.pb-head { display: flex; align-items: center; justify-content: space-between; gap: 8px }
.pb-quick { display: flex; background: var(--line); border-radius: 8px; padding: 2px }
.pb-quick button { border: none; background: none; padding: 4px 9px; border-radius: 6px; font-size: 12px; font-weight: 600; color: var(--text-sub); cursor: pointer; font-family: inherit }
.pb-quick button.on { background: var(--bg2); color: var(--text); box-shadow: 0 1px 2px rgba(15,23,42,.12) }
.pb-quick button:disabled { opacity: .4; cursor: not-allowed }
.people-list { display: flex; flex-direction: column; gap: 2px; max-height: 220px; overflow-y: auto; margin: 0 -4px }
.person { display: flex; align-items: center; gap: 8px; padding: 6px 4px; border-radius: 7px; cursor: pointer }
.person:hover { background: var(--bg2) }
.person input { display: none }
.p-chk { width: 16px; height: 16px; border-radius: 4px; border: 1.5px solid var(--border2); display: flex; align-items: center; justify-content: center; flex-shrink: 0; background: var(--bg2) }
.p-chk svg { opacity: 0 }
.p-chk.on { background: var(--primary); border-color: var(--primary) }
.p-chk.on svg { opacity: 1 }
.p-av { width: 22px; height: 22px; border-radius: 50%; color: #fff; font-size: 9.5px; font-weight: 700; display: flex; align-items: center; justify-content: center; flex-shrink: 0; letter-spacing: -.03em }
.p-name { flex: 1; min-width: 0; font-size: 13.5px; font-weight: 500; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.p-name em { font-style: normal; margin-left: 5px; font-size: 11px; font-weight: 700; color: var(--primary); background: var(--primary-dim); padding: 1px 5px; border-radius: 4px }
.p-cnt { font-size: 12px; color: var(--muted); font-weight: 600 }

/* 상세 */
.detail { width: 440px }
.dt-cal { display: flex; align-items: center; gap: 7px; font-size: 12.5px; font-weight: 600; color: var(--text-sub); margin-bottom: 8px }
.dt-cal i { width: 10px; height: 10px; border-radius: 50% }
.dt-title { display: flex; align-items: center; gap: 6px; font-size: 18px; font-weight: 800; color: var(--text); letter-spacing: -.02em; margin-bottom: 16px; word-break: keep-all }
.dt-rows { display: flex; flex-direction: column; gap: 10px }
.dt-row { display: flex; gap: 12px; font-size: 14px; color: var(--text); line-height: 1.5 }
.dt-row.memo span:last-child { white-space: pre-wrap }
.dk { width: 60px; flex-shrink: 0; font-size: 13px; color: var(--muted); font-weight: 500 }
.chips { display: flex; gap: 6px }
.chip { padding: 2px 9px; border-radius: 6px; font-size: 12px; font-weight: 700 }
.c-busy { background: var(--red-dim); color: var(--red) }
.c-free { background: var(--green-dim); color: var(--green) }
.c-pub { background: var(--primary-dim); color: var(--primary) }
.c-priv { background: var(--bg4); color: var(--text-sub) }
.dt-hint { font-size: 12px; color: var(--muted); margin: 14px 0 0 }
.day-pop { width: 420px }

/* 폼 */
.field { display: flex; flex-direction: column; margin-bottom: 14px }
.field > label, .label-row > label:first-child { font-size: 12.5px; font-weight: 600; color: var(--text-sub); margin-bottom: 6px }
.label-row { display: flex; align-items: center; justify-content: space-between }
.inline-check { display: flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 600; color: var(--text); cursor: pointer; margin-bottom: 6px; white-space: nowrap }
.field .inline-check input { accent-color: var(--primary); width: 16px; height: 16px; padding: 0; margin: 0; flex: none }
.field input, .field select, .field textarea {
  width: 100%; box-sizing: border-box; padding: 10px 12px;
  background: var(--bg3); border: 1px solid var(--border2); border-radius: 9px;
  font-size: 14px; color: var(--text); font-family: inherit; outline: none; font-weight: 500;
  transition: border-color .15s, background .15s;
}
.field textarea { resize: vertical; line-height: 1.5 }
.field input:focus, .field select:focus, .field textarea:focus { border-color: var(--primary); background: var(--bg2) }
.field .error { border-color: var(--red) }
.err { font-size: 12px; color: var(--red); margin-top: 5px; font-weight: 500 }
.when { display: flex; flex-direction: column; gap: 8px }
.when-row { display: flex; align-items: center; gap: 8px }
.when-lbl { width: 30px; flex-shrink: 0; font-size: 13px; font-weight: 600; color: var(--muted) }
.when-row input[type=date] { flex: 1; min-width: 0 }
.when-row select { width: 140px; flex: none }
.row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px }
.seg { display: flex; background: var(--bg3); border: 1px solid var(--border2); border-radius: 9px; padding: 3px }
.seg button {
  flex: 1; padding: 7px 0; border: none; border-radius: 6px; background: transparent;
  font-size: 13px; font-weight: 600; color: var(--text-sub); cursor: pointer; font-family: inherit;
}
.seg button.on { background: var(--bg2); color: var(--primary); box-shadow: 0 1px 3px rgba(0,0,0,.08) }
.busy {
  position: absolute; inset: 0; z-index: 5; border-radius: 14px;
  background: rgba(255,255,255,.75); display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 10px; font-size: 13px; font-weight: 600; color: var(--text);
}
:root[data-theme="dark"] .busy { background: rgba(31,32,38,.8) }

/* 캘린더 폼 */
.cal-form { width: 400px }
.palette { display: flex; gap: 8px; flex-wrap: wrap }
.swatch { width: 28px; height: 28px; border-radius: 50%; border: 3px solid transparent; cursor: pointer; box-shadow: inset 0 0 0 2px rgba(255,255,255,.6) }
.swatch.on { border-color: var(--text) }

@media (max-width: 1100px) {
  .search { width: 200px }
}
@media (max-width: 900px) {
  .cal-page { padding: 12px 8px 20px; height: auto; min-height: calc(100vh - 60px) }
  .side { display: none }
  .main { min-height: calc(100vh - 100px) }
  .week-row { min-height: 96px }
  .toolbar { padding: 12px; gap: 10px }
  .tb-left { width: 100% }
  .tb-title { font-size: 19px; margin-left: auto }
  .tb-right { width: 100% }
  .search { flex: 1; width: auto }
  .views button { padding: 6px 10px }
  .day-cell { padding: 5px 4px }
  .ev-bar { padding: 0 4px; font-size: 11px; box-shadow: none }
  .wd { padding: 8px 4px; text-align: center }
}
</style>
