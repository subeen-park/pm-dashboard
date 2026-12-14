<template>
  <div class="gb-page">
    <div class="gb-card" :class="{ focused: selectedProject }" :style="selectedProject ? { '--pc': projectColor[selectedProject.id] } : null">
      <!-- ── 위: 프로젝트 고르기 ── -->
      <header class="gb-top">
        <div class="top-left">
        <div class="crumb">
          <template v-if="selectedProject">
            <button class="crumb-back" @click="pickProject('all')">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M15 18l-6-6 6-6"/></svg>
              전체 프로젝트
            </button>
            <span class="crumb-sep">/</span>
            <span class="crumb-now">프로젝트 상세</span>
          </template>
          <span v-else class="crumb-now">모든 프로젝트 한눈에 보기</span>
        </div>
        <div class="proj-pick" ref="projPick">
          <button class="pp-btn" @click.stop="projOpen = !projOpen" :aria-expanded="projOpen">
            <span v-if="selectedProject" class="pp-chip" :style="{ background: projectColor[selectedProject.id] }"></span>
            <span class="pp-title">{{ selectedProject ? selectedProject.name : '전체 프로젝트' }}</span>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
          </button>
          <span v-if="selectedProject" class="badge" :class="'b-' + (selectedProject.status || 'pending')">{{ STATUS_LABEL[selectedProject.status || 'pending'] }}</span>
          <span v-if="selectedProject" class="pp-prog" :title="'진행률 ' + (selectedProject.progress || 0) + '%'">
            <span class="pp-prog-bar"><i :style="{ width: (selectedProject.progress || 0) + '%', background: projectColor[selectedProject.id] }"></i></span>
            {{ selectedProject.progress || 0 }}%
          </span>
          <span class="pp-sub">{{ topSub }}</span>

          <div v-if="projOpen" class="pp-menu" @click.stop>
            <div class="pp-search">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg>
              <input v-model="projSearch" placeholder="프로젝트 찾기" ref="projSearchInput" />
            </div>
            <button class="pp-item" :class="{ on: projSel === 'all' }" @click="pickProject('all')">
              <span class="pp-ico">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M3 10h18"/></svg>
              </span>
              <span class="pp-name">전체 프로젝트</span>
              <span class="pp-meta">{{ projects.length }}개</span>
            </button>
            <div class="pp-div"></div>
            <div class="pp-list">
              <button v-for="p in menuProjects" :key="p.id" class="pp-item" :class="{ on: projSel === p.id }" @click="pickProject(p.id)">
                <span class="sdot" :class="'d-' + (p.status || 'pending')"></span>
                <span class="pp-name">{{ p.name }}</span>
                <span class="pp-meta" :class="'t-' + (p.status || 'pending')">{{ shortDue(p) }}</span>
              </button>
              <div v-if="!menuProjects.length" class="pp-empty">찾는 프로젝트가 없어요</div>
            </div>
          </div>
        </div>

        </div>
        <div class="top-right">
          <span class="people" v-if="viewPeople.length" :title="viewPeople.join(', ')">
            <avatar-stack :value="viewPeople.join(',')" :max="4" :size="28" />
          </span>
          <button class="btn-new" @click="$emit('new')">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
            새 프로젝트
          </button>
        </div>
      </header>

      <!-- ── 도구 줄 ── -->
      <div class="gb-tools">
        <label class="chk">
          <input type="checkbox" v-model="hideDone" />
          <span class="chk-box"><svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg></span>
          완료 숨기기
        </label>
        <div class="search">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg>
          <input v-model="search" placeholder="업무·담당자 검색" aria-label="업무 검색" />
        </div>

        <div class="tools-right">
          <button v-if="selectedProject" class="tool" @click="openAdd(selectedProject.id, '')" title="업무 추가">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
            <span>업무 추가</span>
          </button>
          <span class="sep" v-if="selectedProject"></span>

          <!-- 필터 -->
          <div class="pop-wrap" ref="filterWrap">
            <button class="tool" :class="{ active: statusFilter.length || personFilter }" @click.stop="filterOpen = !filterOpen">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 6h16M7 12h10M10 18h4"/></svg>
              <span>필터{{ filterCount ? ' ' + filterCount : '' }}</span>
            </button>
            <div v-if="filterOpen" class="pop filter-pop" @click.stop>
              <div class="pop-head">상태</div>
              <label v-for="s in STATUS_ITEMS" :key="s.key" class="pop-check">
                <input type="checkbox" :value="s.key" v-model="statusFilter" />
                <span class="sdot" :class="'d-' + s.key"></span>{{ s.label }}
              </label>
              <div class="pop-head">담당자</div>
              <select v-model="personFilter" class="pop-select">
                <option value="">전체</option>
                <option v-for="n in allPeople" :key="n" :value="n">{{ n }}</option>
              </select>
              <button class="pop-reset" @click="statusFilter = []; personFilter = ''">필터 지우기</button>
            </div>
          </div>
          <span class="sep"></span>

          <button class="tool icon" @click="zoom(1)" :disabled="zoomIdx === ZOOMS.length - 1" title="크게 보기">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3M8 11h6M11 8v6"/></svg>
          </button>
          <button class="tool icon" @click="zoom(-1)" :disabled="zoomIdx === 0" title="작게 보기">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3M8 11h6"/></svg>
          </button>
          <span class="sep"></span>
          <button class="tool icon" @click="shift(-1)" aria-label="이전 기간">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M15 18l-6-6 6-6"/></svg>
          </button>
          <button class="tool keep" @click="goToday"><span>오늘</span></button>
          <button class="tool icon" @click="shift(1)" aria-label="다음 기간">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18l6-6-6-6"/></svg>
          </button>

          <template v-if="selectedProject">
            <span class="sep"></span>
            <div class="pop-wrap" ref="moreWrap">
              <button class="tool icon" @click.stop="moreOpen = !moreOpen" aria-label="프로젝트 메뉴">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="5" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="12" cy="19" r="1.8"/></svg>
              </button>
              <div v-if="moreOpen" class="pop menu-pop" @click.stop>
                <button class="m-item" @click="moreOpen = false; $emit('select', selectedProject)">보드·담당자별 보기</button>
                <button class="m-item" @click="moreOpen = false; $emit('edit', selectedProject)">프로젝트 정보 수정</button>
                <template v-if="canDelete(selectedProject)">
                  <div class="m-div"></div>
                  <button class="m-item danger" @click="moreOpen = false; askDeleteProject(selectedProject)">프로젝트 삭제</button>
                </template>
              </div>
            </div>
          </template>
        </div>
      </div>

      <!-- ── 본문: 왼쪽 표 + 오른쪽 간트 ── -->
      <div class="gb-body">
        <div class="grid-wrap">
          <!-- 머리글 -->
          <div class="g-row g-header">
            <div class="col-left head-left">
              <button class="collapse-all" @click="toggleAll" :title="allCollapsed ? '모두 펼치기' : '모두 접기'">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M7 15l5 5 5-5M7 9l5-5 5 5"/></svg>
              </button>
              <span class="h-title">업무명</span>
              <span class="h-dur">기간</span>
              <span class="h-pct">진행률</span>
            </div>
            <div class="col-right" ref="scale">
              <div class="months">
                <span v-for="m in months" :key="m.key" :style="{ left: m.x + 'px' }">{{ m.label }}</span>
              </div>
              <div class="days">
                <span v-for="d in dates" :key="d.key" class="day" :class="{ we: d.we, today: d.today }" :style="{ left: d.x + 'px', width: CW + 'px' }">
                  <template v-if="showDayLabels || d.today || d.wday === 1">
                    <em v-if="CW >= 44">{{ d.wd }}</em><b>{{ d.day }}</b>
                  </template>
                </span>
              </div>
            </div>
          </div>

          <!-- 내용 -->
          <div class="g-scroll" ref="scroller" :key="projSel">
            <div class="g-inner">
            <div class="bg-cols">
              <div class="col-left"></div>
              <div class="col-right">
                <span v-for="d in weekendCols" :key="'w' + d.key" class="we-col" :style="{ left: d.x + 'px', width: CW + 'px' }"></span>
                <span v-if="todayX !== null" class="today-line" :style="{ left: todayX + 'px' }"></span>
              </div>
            </div>

            <template v-if="showSkeleton">
              <div v-for="i in 9" :key="'sk' + i" class="g-row sk-row" :class="{ 'sk-sec': i === 1 || i === 6 }">
                <div class="col-left sk-left">
                  <span class="sk sk-dot"></span>
                  <span class="sk sk-text" :style="{ width: (i === 1 || i === 6 ? 140 : 90 + (i * 37) % 80) + 'px' }"></span>
                  <span class="sk sk-num"></span>
                </div>
                <div class="col-right">
                  <span class="sk sk-bar" :style="{ left: (6 + (i * 13) % 40) + '%', width: (i === 1 || i === 6 ? 50 : 10 + (i * 7) % 22) + '%' }"></span>
                </div>
              </div>
            </template>
            <div v-else-if="!sections.length" class="g-empty">
              <template v-if="search || statusFilter.length || personFilter || hideDone">조건에 맞는 업무가 없어요</template>
              <template v-else-if="selectedProject">아직 업무가 없어요. 위의 "업무 추가"로 시작하세요</template>
              <template v-else>아직 프로젝트가 없어요. "새 프로젝트"로 시작하세요</template>
            </div>

            <template v-for="sec in (showSkeleton ? [] : sections)" :key="sec.key">
              <!-- 묶음(프로젝트 또는 항목) 줄 -->
              <div class="g-row sec-row">
                <div class="col-left sec-left" @click="toggleSection(sec.key)">
                  <span class="chev" :class="{ shut: isCollapsed(sec.key) }">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
                  </span>
                  <span class="sec-name" :title="sec.name">{{ sec.name }}</span>
                  <button v-if="!selectedProject" class="sec-open" @click.stop="pickProject(sec.projectId)" title="이 프로젝트만 보기">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18l6-6-6-6"/></svg>
                  </button>
                  <span class="dur strong">{{ sec.duration ? sec.duration + '일' : '-' }}</span>
                  <span class="pct strong">{{ sec.progress }}%<ring :p="sec.progress" :c="ringColor(sec.progress)" /></span>
                </div>
                <div class="col-right">
                  <template v-if="sec.bar">
                    <span class="sum-bar" :style="{ left: sec.bar.x + 'px', width: sec.bar.w + 'px' }"></span>
                    <span class="sum-label" :style="{ left: (sec.bar.x + sec.bar.w + 8) + 'px' }">{{ sec.name }}</span>
                  </template>
                </div>
              </div>

              <template v-if="!isCollapsed(sec.key)">
                <div v-for="r in sec.rows" :key="r.task.id" class="g-row task-row"
                     :class="{ hl: menu.task && menu.task.id === r.task.id, dragging: drag && drag.task.id === r.task.id }"
                     @contextmenu.prevent="openMenu($event, r.task)">
                  <div class="col-left task-left" @dblclick="openEdit(r.task)">
                    <button class="done-btn" :class="{ on: r.done, locked: !canChangeStatus(r.task) }" @click="toggleDone(r.task)" :title="!canChangeStatus(r.task) ? lockMsg : (r.done ? '완료 취소' : '완료로 표시')">
                      <svg v-if="r.done" width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>
                    </button>
                    <span class="t-name" :class="{ done: r.done }" :title="r.task.task">{{ r.task.task }}</span>
                    <span v-if="!selectedProject && r.task.group" class="t-group">{{ r.task.group }}</span>
                    <span class="dur">{{ r.duration ? r.duration + '일' : '-' }}</span>
                    <button class="pct pct-btn" :class="{ locked: !canChangeStatus(r.task) }" @click.stop="openProgress($event, r.task)"
                      :title="canChangeStatus(r.task) ? '눌러서 진행률 바꾸기' : lockMsg">{{ r.task.progress || 0 }}%<ring :p="r.task.progress || 0" :c="ringColor(r.task.progress || 0)" /></button>
                  </div>
                  <div class="col-right">
                    <div v-if="r.bar" class="bar" :class="{ clipL: r.bar.clipL, clipR: r.bar.clipR, solid: r.done, saving: savingIds.includes(r.task.id) }"
                         :style="{ left: r.bar.x + 'px', width: r.bar.w + 'px', '--c': r.color }"
                         :title="barTitle(r)"
                         @pointerdown="startDrag($event, r.task, 'move')">
                      <div class="bar-fill" :style="{ width: (r.task.progress || 0) + '%' }"></div>
                      <span class="grip l" @pointerdown.stop="startDrag($event, r.task, 'start')"></span>
                      <span v-if="r.done" class="bar-check">
                        <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>
                      </span>
                      <span v-else-if="r.firstPerson" class="bar-av" :style="{ background: avatarColor(r.firstPerson) }">{{ initials(r.firstPerson) }}</span>
                      <span v-if="r.label === 'in'" class="bar-label">{{ r.task.task }}</span>
                      <span class="grip r" @pointerdown.stop="startDrag($event, r.task, 'end')"></span>
                    </div>
                    
                    <span v-if="drag && drag.task.id === r.task.id && drag.moved && r.bar" class="drag-tip" :style="{ left: (r.bar.x + r.bar.w + 8) + 'px' }">{{ dragLabel }}</span>
                    <button v-if="!r.bar && r.out" class="out" :class="'out-' + r.out" @click="jumpTo(r.task)">{{ r.out === 'left' ? '‹ ' : '' }}{{ r.range }}{{ r.out === 'right' ? ' ›' : '' }}</button>
                    <button v-else-if="!r.bar" class="out out-none" @click="openEdit(r.task)">날짜 넣기</button>
                  </div>
                </div>

                <!-- + 업무 / + 항목 -->
                <div class="g-row add-row">
                  <div class="col-left add-left">
                    <button class="add-btn" @click="openAdd(sec.projectId, sec.group)">
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
                      업무
                    </button>
                    <button v-if="selectedProject" class="add-btn" @click="openAdd(sec.projectId, '__new__')">
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
                      항목
                    </button>
                  </div>
                  <div class="col-right"></div>
                </div>
              </template>
            </template>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ── 막대 메뉴 (클릭·오른쪽 클릭) ── -->
    <div v-if="menu.task" class="ctx" :style="{ top: menu.y + 'px', left: menu.x + 'px' }" @click.stop @contextmenu.prevent>
      <button class="m-item" :class="{ disabled: !canChangeStatus(menu.task) }" @mouseenter="menu.sub = null" @click="toggleDone(menu.task); closeCtx()">
        <span class="m-ico"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="9"/><path v-if="isDone(menu.task)" d="M8 12l3 3 5-6" stroke-linecap="round" stroke-linejoin="round"/></svg></span>
        {{ isDone(menu.task) ? '완료 취소' : '완료로 표시' }}
      </button>
      <div class="m-div"></div>
      <button class="m-item" @mouseenter="menu.sub = null" @click="openEdit(menu.task); closeCtx()">
        <span class="m-ico"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg></span>
        수정
      </button>
      <div class="m-item has-sub" @mouseenter="menu.sub = 'color'" :class="{ open: menu.sub === 'color' }" @click="menu.sub = 'color'">
        <span class="m-ico"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22a10 10 0 1 1 10-10c0 2.8-2.2 4-4 4h-2a2 2 0 0 0-1 3.7A2 2 0 0 1 12 22Z"/><circle cx="7.5" cy="10.5" r="1.2"/><circle cx="12" cy="7.5" r="1.2"/><circle cx="16.5" cy="10.5" r="1.2"/></svg></span>
        색상
        <svg class="m-arrow" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18l6-6-6-6"/></svg>
        <div v-if="menu.sub === 'color'" class="sub color-sub" :class="{ left: menu.subLeft, up: menu.subUp }">
          <button class="sw auto" :class="{ on: !menu.task.color }" @click.stop="setColor(menu.task, '')" title="기본 색">자동</button>
          <button v-for="c in COLORS" :key="c" class="sw" :class="{ on: menu.task.color === c }" :style="{ background: c }" @click.stop="setColor(menu.task, c)" :aria-label="'색상 ' + c"></button>
        </div>
      </div>
      <div v-if="!canChangeStatus(menu.task)" class="m-item disabled" @mouseenter="menu.sub = null" :title="lockMsg">
        <span class="m-ico"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg></span>
        진행률 {{ menu.task.progress || 0 }}%
        <span class="m-lock">잠김</span>
      </div>
      <div v-else class="m-item has-sub" @mouseenter="menu.sub = 'progress'" :class="{ open: menu.sub === 'progress' }" @click="menu.sub = 'progress'">
        <span class="m-ico"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 21V4M5 4h11l-2 4 2 4H5"/></svg></span>
        진행률
        <svg class="m-arrow" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18l6-6-6-6"/></svg>
        <div v-if="menu.sub === 'progress'" class="sub prog-sub" :class="{ left: menu.subLeft, up: menu.subUp }">
          <button v-for="n in PROGRESS_STEPS" :key="n" class="p-item" :class="{ on: (menu.task.progress || 0) === n }" @click.stop="setProgress(menu.task, n)">{{ n }}%</button>
        </div>
      </div>
      <button class="m-item" @mouseenter="menu.sub = null" @click="duplicate(menu.task); closeCtx()">
        <span class="m-ico"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/></svg></span>
        복제
      </button>
      <template v-if="canDelete(menu.task)">
        <div class="m-div"></div>
        <button class="m-item danger" @mouseenter="menu.sub = null" @click="askDeleteTask(menu.task); closeCtx()">
          <span class="m-ico"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"/></svg></span>
          삭제
        </button>
      </template>
    </div>

    <task-form v-model="form.open" :edit-task="form.editTask" :project-id="form.projectId" :preset="form.preset" :groups="form.groups"
      @save="saveForm" @delete="removeTask" />

    <confirm-modal :open="confirm.open" :title="confirm.title" :description="confirm.desc" confirm-text="삭제" cancel-text="취소"
      variant="danger" :loading="confirm.loading" @confirm="doConfirm" @cancel="confirm.open = false" />
  </div>
</template>

<script>
import { h } from 'vue'
import { STATUS_LABEL, getStatus, statusPatch } from '../utils.js'
import { api } from '../api/index.js'
import { splitPeople, GROUP_PALETTE, avatarColor, initials } from '../wbsKit.js'
import { canDelete, canChangeStatus, PROGRESS_LOCK_MSG } from '../auth.js'
import ConfirmModal from './ConfirmModal.vue'
import AvatarStack from './AvatarStack.vue'
import TaskForm from './TaskForm.vue'

// 진행률 링 (작은 원형)
const Ring = {
  props: { p: { type: Number, default: 0 }, c: { type: String, default: '#3182f6' } },
  setup(props) {
    return () => {
      const r = 7, len = 2 * Math.PI * r
      return h('svg', { width: 18, height: 18, viewBox: '0 0 18 18', class: 'ring' }, [
        h('circle', { cx: 9, cy: 9, r, fill: 'none', stroke: 'currentColor', 'stroke-opacity': 0.14, 'stroke-width': 2.4 }),
        h('circle', { cx: 9, cy: 9, r, fill: 'none', stroke: props.c, 'stroke-width': 2.4, 'stroke-linecap': 'round',
          'stroke-dasharray': `${len * Math.min(100, props.p) / 100} ${len}`, transform: 'rotate(-90 9 9)' }),
      ])
    }
  },
}

const STATUS_ITEMS = [
  { key: 'overdue', label: '지연' }, { key: 'risk', label: '마감 임박' }, { key: 'progress', label: '진행중' },
  { key: 'pending', label: '대기' }, { key: 'done', label: '완료' }, { key: 'hold', label: '보류' },
]
const URGENCY = { overdue: 0, risk: 1, progress: 2, pending: 3, hold: 4, done: 5 }
const ZOOMS = [91, 56, 35, 21, 14]          // 화면에 보이는 날 수 (오른쪽일수록 크게)
const COLORS = ['#3182f6', '#22c3ee', '#2dd4bf', '#8b5cf6', '#f472b6', '#fb7185', '#fb923c', '#facc15', '#4ade80', '#94a3b8']
const PROGRESS_STEPS = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
const WD = ['일', '월', '화', '수', '목', '금', '토']
const SEL_KEY = 'wbs-board-project'
const DAY = 86400000
const pad = n => String(n).padStart(2, '0')
const keyOf = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
const toDate = s => new Date(s + 'T00:00:00')
const addDays = (d, n) => { const r = new Date(d); r.setDate(r.getDate() + n); return r }
const addKey = (k, n) => keyOf(addDays(toDate(k), n))
const daysBetween = (a, b) => Math.round((toDate(b) - toDate(a)) / DAY) + 1
const md = k => `${Number(k.slice(5, 7))}/${Number(k.slice(8, 10))}`

export default {
  name: 'WBSList',
  components: { ConfirmModal, AvatarStack, TaskForm, Ring },
  props: { projects: Array, loading: { type: Boolean, default: false } },
  emits: ['select', 'new', 'edit', 'delete', 'toast', 'refresh'],
  data() {
    let projSel = 'all'
    try { projSel = sessionStorage.getItem(SEL_KEY) || 'all' } catch (e) { /* 저장 불가 */ }
    return {
      STATUS_LABEL, STATUS_ITEMS, ZOOMS, COLORS, PROGRESS_STEPS, lockMsg: PROGRESS_LOCK_MSG,
      tasks: [], tasksLoading: false,
      projSel, projOpen: false, projSearch: '',
      search: '', hideDone: false, statusFilter: [], personFilter: '', filterOpen: false, moreOpen: false,
      zoomIdx: 2, offset: 0, collapsed: [],
      scaleW: 900,
      menu: { task: null, x: 0, y: 0, sub: null, subLeft: false },
      drag: null,
      savingIds: [],
      form: { open: false, editTask: null, projectId: '', preset: null, groups: [] },
      confirm: { open: false, title: '', desc: '', loading: false, action: null },
    }
  },
  computed: {
    todayKey() { return keyOf(new Date()) },
    projectById() { const m = {}; (this.projects || []).forEach(p => { m[p.id] = p }); return m },
    selectedProject() { return this.projSel === 'all' ? null : (this.projectById[this.projSel] || null) },
    urgentProjects() {
      return [...(this.projects || [])].sort((a, b) =>
        (URGENCY[a.status || 'pending'] - URGENCY[b.status || 'pending']) || (a.endDate || '9999').localeCompare(b.endDate || '9999'))
    },
    menuProjects() {
      const q = this.projSearch.trim().toLowerCase()
      return q ? this.urgentProjects.filter(p => p.name.toLowerCase().includes(q)) : this.urgentProjects
    },
    projectColor() { const m = {}; (this.projects || []).forEach((p, i) => { m[p.id] = GROUP_PALETTE[i % GROUP_PALETTE.length] }); return m },
    topSub() {
      if (this.selectedProject) return this.dueText(this.selectedProject)
      if (this.showSkeleton) return `프로젝트 ${(this.projects || []).length}개 · 업무 불러오는 중`
      return `프로젝트 ${(this.projects || []).length}개 · 업무 ${this.tasks.length}개`
    },
    scopeTasks() { return this.selectedProject ? this.tasks.filter(t => t.projectId === this.selectedProject.id) : this.tasks },
    allPeople() {
      const s = new Set(); this.scopeTasks.forEach(t => splitPeople(t.assignee).forEach(n => s.add(n)))
      return [...s].sort((a, b) => a.localeCompare(b, 'ko'))
    },
    viewPeople() { return this.allPeople },
    filterCount() { return this.statusFilter.length + (this.personFilter ? 1 : 0) },
    filteredTasks() {
      const q = this.search.trim().toLowerCase()
      return this.scopeTasks.filter(t => {
        if (this.hideDone && this.isDone(t)) return false
        if (this.statusFilter.length && !this.statusFilter.includes(getStatus(t))) return false
        if (this.personFilter && !splitPeople(t.assignee).includes(this.personFilter)) return false
        if (q && !(t.task || '').toLowerCase().includes(q) && !(t.assignee || '').toLowerCase().includes(q) && !(t.group || '').toLowerCase().includes(q)) return false
        return true
      })
    },
    groupColor() {
      const m = {}, order = []
      this.scopeTasks.forEach(t => { const g = t.group || '미분류'; if (!order.includes(g)) order.push(g) })
      order.forEach((g, i) => { m[g] = GROUP_PALETTE[i % GROUP_PALETTE.length] })
      return m
    },
    // ── 기간 ──
    visibleDays() { return ZOOMS[this.zoomIdx] },
    rangeStart() { return addDays(toDate(this.todayKey), -Math.round(this.visibleDays * 0.25) + this.offset) },
    rangeEnd() { return addDays(this.rangeStart, this.visibleDays - 1) },
    CW() { return Math.max(6, this.scaleW / this.visibleDays) },
    showDayLabels() { return this.CW >= 22 },
    dates() {
      const out = []
      for (let i = 0; i < this.visibleDays; i++) {
        const d = addDays(this.rangeStart, i), k = keyOf(d), w = d.getDay()
        out.push({ key: k, x: i * this.CW, day: d.getDate(), wday: w, wd: WD[w], we: w === 0 || w === 6, today: k === this.todayKey })
      }
      return out
    },
    weekendCols() { return this.CW >= 8 ? this.dates.filter(d => d.we) : [] },
    months() {
      const out = []
      this.dates.forEach((d, i) => {
        if (i === 0 || d.day === 1) {
          const dt = toDate(d.key)
          out.push({ key: d.key, x: d.x, label: `${dt.getFullYear()}년 ${dt.getMonth() + 1}월` })
        }
      })
      // 바로 다음 달 이름과 겹치면 첫 칸 이름은 생략
      return out.filter((m, i) => !(i === 0 && out[1] && out[1].x - m.x < 100))
    },
    todayX() { const i = this.dates.findIndex(d => d.today); return i < 0 ? null : i * this.CW + this.CW / 2 },
    dragLabel() {
      if (!this.drag) return ''
      const p = this.previewDates(this.drag.task)
      return p ? `${md(p.start)} ~ ${md(p.end)} (${daysBetween(p.start, p.end)}일)` : ''
    },
    // ── 묶음과 줄 ──
    sections() {
      const out = []
      if (this.selectedProject) {
        const groups = {}, order = []
        this.filteredTasks.forEach(t => { const g = t.group || '미분류'; if (!groups[g]) { groups[g] = []; order.push(g) } groups[g].push(t) })
        const first = g => groups[g].map(t => t.startDate || t.endDate || '9999').sort()[0]
        order.sort((a, b) => first(a).localeCompare(first(b)))
        order.forEach(g => out.push(this.makeSection('g:' + g, g, this.selectedProject.id, g, groups[g], null)))
      } else {
        const byP = {}
        this.filteredTasks.forEach(t => { (byP[t.projectId] = byP[t.projectId] || []).push(t) })
        const filtering = this.search || this.statusFilter.length || this.personFilter || this.hideDone
        this.urgentProjects.forEach(p => {
          const list = byP[p.id] || []
          if (!list.length && filtering) return
          out.push(this.makeSection('p:' + p.id, p.name, p.id, '', list, p))
        })
      }
      return out
    },
    showSkeleton() { return (this.tasksLoading || this.loading) && !this.tasks.length && (this.projects || []).length > 0 },
    allCollapsed() { return this.sections.length > 0 && this.sections.every(s => this.collapsed.includes(s.key)) },
  },
  watch: {
    projects: {
      immediate: true,
      handler(list, old) {
        const ids = (list || []).map(p => p.id).join(',')
        const oldIds = (old || []).map(p => p.id).join(',')
        if (ids !== oldIds || !this.tasks.length) this.loadTasks()
      },
    },
    projSel(v) {
      try { sessionStorage.setItem(SEL_KEY, v) } catch (e) { /* 무시 */ }
      this.collapsed = []
    },
    projOpen(v) { if (v) { this.projSearch = ''; this.$nextTick(() => this.$refs.projSearchInput && this.$refs.projSearchInput.focus()) } },
  },
  mounted() {
    document.addEventListener('click', this.onDocClick)
    document.addEventListener('keydown', this.onKey)
    this.$nextTick(() => {
      const el = this.$refs.scale
      if (!el) return
      this.scaleW = el.clientWidth || this.scaleW
      if (typeof ResizeObserver !== 'undefined') {
        this._ro = new ResizeObserver(() => { this.scaleW = el.clientWidth || this.scaleW })
        this._ro.observe(el)
      }
    })
  },
  beforeUnmount() {
    document.removeEventListener('click', this.onDocClick)
    document.removeEventListener('keydown', this.onKey)
    window.removeEventListener('pointermove', this.onDragMove)
    window.removeEventListener('pointerup', this.onDragEnd)
    if (this._ro) this._ro.disconnect()
  },
  methods: {
    canDelete, canChangeStatus, avatarColor, initials,
    // ── 불러오기 ──
    async loadTasks() {
      if (!this.projects || !this.projects.length) { this.tasks = []; return }
      this.tasksLoading = true
      try {
        this.tasks = await api.getAllTasks()
      } catch (e) {
        // 예전 서버: 프로젝트마다 불러와서 합침
        const lists = await Promise.all(this.projects.map(p => api.getTasks(p.id).then(ts => ts.map(t => ({ ...t, projectId: p.id }))).catch(() => [])))
        this.tasks = lists.flat()
      } finally { this.tasksLoading = false }
    },
    // ── 표시 계산 ──
    isDone(t) { return getStatus(t) === 'done' },
    ringColor(p) { return p >= 100 ? '#2fb67b' : '#3182f6' },
    spanOf(t) {
      const s = t.startDate || t.endDate, e = t.endDate || t.startDate
      if (!s) return null
      return s <= e ? { start: s, end: e } : { start: e, end: s }
    },
    previewDates(t) {
      const sp = this.spanOf(t)
      if (!this.drag || this.drag.task.id !== t.id || !sp) return sp
      const d = this.drag.dDays
      if (this.drag.mode === 'move') return { start: addKey(sp.start, d), end: addKey(sp.end, d) }
      if (this.drag.mode === 'start') { const s = addKey(sp.start, d); return { start: s <= sp.end ? s : sp.end, end: sp.end } }
      const e = addKey(sp.end, d); return { start: sp.start, end: e >= sp.start ? e : sp.start }
    },
    barOf(start, end) {
      const a = toDate(start), b = toDate(end)
      if (b < this.rangeStart) return { out: 'left' }
      if (a > this.rangeEnd) return { out: 'right' }
      const vs = a < this.rangeStart ? this.rangeStart : a
      const ve = b > this.rangeEnd ? this.rangeEnd : b
      const i0 = Math.round((vs - this.rangeStart) / DAY), n = Math.round((ve - vs) / DAY) + 1
      return { x: i0 * this.CW + 2, w: Math.max(14, n * this.CW - 4), clipL: a < this.rangeStart, clipR: b > this.rangeEnd }
    },
    makeSection(key, name, projectId, group, list, project) {
      const rows = list.slice().sort((a, b) => (a.startDate || a.endDate || '9').localeCompare(b.startDate || b.endDate || '9')).map(t => {
        const sp = this.previewDates(t)
        const b = sp ? this.barOf(sp.start, sp.end) : null
        const people = splitPeople(t.assignee)
        return {
          task: t, done: this.isDone(t), duration: sp ? daysBetween(sp.start, sp.end) : null,
          color: t.color || (this.selectedProject ? this.groupColor[t.group || '미분류'] : this.projectColor[t.projectId]) || '#3182f6',
          firstPerson: people[0] || '',
          label: b && !b.out ? this.labelSide(t.task, b) : null,
          bar: b && !b.out ? b : null, out: b && b.out ? b.out : null,
          range: sp ? `${md(sp.start)}~${md(sp.end)}` : '',
        }
      })
      const spans = list.map(t => this.spanOf(t)).filter(Boolean)
      const start = spans.map(s => s.start).sort()[0]
      let end = spans.map(s => s.end).sort().slice(-1)[0]
      if (project && project.endDate && end && project.endDate > end) end = project.endDate
      const sb = start && end ? this.barOf(start, end) : null
      const progress = project ? (project.progress || 0)
        : (list.length ? Math.round(list.reduce((s, t) => s + (t.progress || 0), 0) / list.length) : 0)
      return {
        key, name, projectId, group, rows, progress,
        duration: start && end ? daysBetween(start, end) : null,
        bar: sb && !sb.out ? sb : null,
      }
    },
    // 글자 폭을 실제로 재서: 막대 안에 들어가면 안, 아니면 오른쪽(공간 없으면 왼쪽)
    textW(str) {
      if (!this._ctx) { const c = document.createElement('canvas'); this._ctx = c.getContext('2d') }
      this._ctx.font = "600 13px 'Pretendard Variable', Pretendard, 'Noto Sans KR', sans-serif"
      return Math.ceil(this._ctx.measureText(str || '').width)
    },
    labelSide(text, b) {
      // 글자는 막대 안에만. 다 안 들어가면 말줄임, 너무 짧으면 생략(왼쪽 표에 같은 이름이 있음)
      if (b.w >= this.textW(text) + 42) return 'in'
      if (b.w >= 84) return 'in'
      return null
    },
    barTitle(r) {
      const t = r.task, sp = this.spanOf(t)
      return `${t.task}${sp ? '\n' + sp.start + ' ~ ' + sp.end : ''}\n진행률 ${t.progress || 0}%${t.assignee ? '\n담당: ' + t.assignee : ''}\n\n끌어서 옮기기 · 양 끝을 끌어서 기간 조절 · 눌러서 메뉴`
    },
    daysLeft(p) { return p.endDate ? Math.round((toDate(p.endDate) - toDate(this.todayKey)) / DAY) : null },
    shortDue(p) {
      const d = this.daysLeft(p)
      if (p.status === 'done') return '완료'
      if (d === null) return ''
      if (d < 0) return `${-d}일 지남`
      if (d === 0) return '오늘 마감'
      return `D-${d}`
    },
    dueText(p) {
      if (!p.endDate) return '마감일 없음'
      const d = this.daysLeft(p), when = `${md(p.endDate)} 마감`
      if (p.status === 'done') return `${when} · 완료`
      if (d < 0) return `${when} · ${-d}일 지남`
      if (d === 0) return `${when} · 오늘`
      return `${when} · ${d}일 남음`
    },
    // ── 조작: 보기 ──
    pickProject(id) { this.projSel = id; this.projOpen = false; this.offset = 0 },
    zoom(dir) { this.zoomIdx = Math.max(0, Math.min(ZOOMS.length - 1, this.zoomIdx + dir)) },
    shift(dir) { this.offset += dir * Math.max(7, Math.round(this.visibleDays / 2)) },
    goToday() { this.offset = 0 },
    jumpTo(t) {
      const sp = this.spanOf(t); if (!sp) return
      this.offset = Math.round((toDate(sp.start) - toDate(this.todayKey)) / DAY) + Math.round(this.visibleDays * 0.25) - 2
    },
    isCollapsed(k) { return this.collapsed.includes(k) },
    toggleSection(k) { this.collapsed = this.isCollapsed(k) ? this.collapsed.filter(x => x !== k) : [...this.collapsed, k] },
    toggleAll() { this.collapsed = this.allCollapsed ? [] : this.sections.map(s => s.key) },
    onDocClick(e) {
      if (this.projOpen && this.$refs.projPick && !this.$refs.projPick.contains(e.target)) this.projOpen = false
      if (this.filterOpen && this.$refs.filterWrap && !this.$refs.filterWrap.contains(e.target)) this.filterOpen = false
      if (this.moreOpen && this.$refs.moreWrap && !this.$refs.moreWrap.contains(e.target)) this.moreOpen = false
      if (this._skipDocClick) return
      if (this.menu.task && !(e.target.closest && e.target.closest('.ctx'))) this.closeCtx()
    },
    onKey(e) { if (e.key === 'Escape') { this.closeCtx(); this.projOpen = false; this.filterOpen = false; this.moreOpen = false } },
    // ── 막대 메뉴 ──
    openMenu(e, task) {
      const W = window.innerWidth, H = window.innerHeight
      const x = Math.min(e.clientX + 4, W - 220), y = Math.min(e.clientY + 4, H - 330)
      this.menu = { task, x, y, sub: null, subLeft: x + 220 + 200 > W, subUp: y + 360 > H }
    },
    closeCtx() { this.menu = { task: null, x: 0, y: 0, sub: null, subLeft: false } },
    // ── 저장 (화면 먼저 바꾸고, 실패하면 되돌림) ──
    async patchTask(task, patch, okMsg) {
      const idx = this.tasks.findIndex(t => t.id === task.id)
      if (idx < 0) return
      const before = { ...this.tasks[idx] }
      const next = { ...before, ...patch }
      this.tasks.splice(idx, 1, next)
      this.savingIds = [...this.savingIds, task.id]
      try {
        await api.updateTask(before.projectId, before.id, next)
        if (okMsg) this.$emit('toast', { msg: okMsg, type: 'ok' })
        this.$emit('refresh')
      } catch (e) {
        const i = this.tasks.findIndex(t => t.id === task.id)
        if (i >= 0) this.tasks.splice(i, 1, before)
        this.$emit('toast', { msg: '저장 실패: ' + e.message, type: 'err' })
      } finally { this.savingIds = this.savingIds.filter(id => id !== task.id) }
    },
    lockedToast() { this.$emit('toast', { msg: PROGRESS_LOCK_MSG, type: 'info' }) },
    openProgress(e, task) {
      if (!canChangeStatus(task)) { this.lockedToast(); return }
      this._skipDocClick = true
      setTimeout(() => { this._skipDocClick = false }, 0)
      this.openMenu(e, task)
      this.menu.sub = 'progress'
    },
    toggleDone(task) {
      if (!canChangeStatus(task)) { this.lockedToast(); return }
      const done = this.isDone(task)
      this.patchTask(task, statusPatch(task, done ? '진행중' : '완료'), done ? `'${task.task}' 완료 취소` : `'${task.task}' 완료`)
    },
    setColor(task, c) { this.patchTask(task, { color: c }); this.closeCtx() },
    setProgress(task, n) {
      if (!canChangeStatus(task)) { this.lockedToast(); this.closeCtx(); return }
      const patch = { progress: n }
      const label = task.statusLabel || ''
      if (n >= 100) patch.statusLabel = '완료'
      else if (/완료/.test(label)) patch.statusLabel = n > 0 ? '진행중' : '대기'
      else if (n > 0 && (!label || /대기/.test(label))) patch.statusLabel = '진행중'
      this.patchTask(task, patch, `진행률 ${n}%`)
      this.closeCtx()
    },
    async duplicate(task) {
      const copy = { ...task, task: task.task + ' (복사)' }
      delete copy.id; delete copy.createdBy
      try {
        const res = await api.createTask(task.projectId, copy)
        this.tasks.push({ ...copy, id: res.id, projectId: task.projectId, createdBy: res.createdBy || '' })
        this.$emit('toast', { msg: '업무를 복제했어요', type: 'ok' })
        this.$emit('refresh')
      } catch (e) { this.$emit('toast', { msg: '복제 실패: ' + e.message, type: 'err' }) }
    },
    // ── 끌어서 옮기기 / 기간 조절 ──
    startDrag(e, task, mode) {
      if (e.button !== 0) return
      e.preventDefault()
      this.closeCtx()
      this.drag = { task, mode, x0: e.clientX, dDays: 0, moved: false }
      window.addEventListener('pointermove', this.onDragMove)
      window.addEventListener('pointerup', this.onDragEnd)
    },
    onDragMove(e) {
      if (!this.drag) return
      const dx = e.clientX - this.drag.x0
      if (Math.abs(dx) > 4) this.drag.moved = true
      if (this.drag.moved) this.drag.dDays = Math.round(dx / this.CW)
    },
    onDragEnd(e) {
      window.removeEventListener('pointermove', this.onDragMove)
      window.removeEventListener('pointerup', this.onDragEnd)
      const d = this.drag
      if (!d) return
      if (!d.moved) {
        this.drag = null
        // 바로 뒤따르는 click 이 메뉴를 닫지 않도록 한 박자 쉼
        this._skipDocClick = true
        setTimeout(() => { this._skipDocClick = false }, 0)
        this.openMenu(e, d.task)
        return
      }
      this._skipDocClick = true
      setTimeout(() => { this._skipDocClick = false }, 0)
      const p = this.previewDates(d.task)
      this.drag = null
      const sp = this.spanOf(d.task)
      if (!sp || !p || (p.start === sp.start && p.end === sp.end)) return
      this.patchTask(d.task, { startDate: p.start, endDate: p.end }, `'${d.task.task}' ${md(p.start)} ~ ${md(p.end)}`)
    },
    // ── 추가 / 수정 / 삭제 ──
    groupsOfProject(pid) { return [...new Set(this.tasks.filter(t => t.projectId === pid).map(t => t.group).filter(Boolean))] },
    openAdd(projectId, group) {
      const start = this.todayKey
      this.form = {
        open: true, editTask: null, projectId,
        preset: { group: group === '__new__' ? '' : (group || ''), startDate: start, endDate: addKey(start, 6) },
        groups: this.groupsOfProject(projectId),
      }
    },
    openEdit(task) {
      this.form = { open: true, editTask: { ...task }, projectId: task.projectId, preset: null, groups: this.groupsOfProject(task.projectId) }
    },
    async saveForm(f) {
      const pid = this.form.projectId
      try {
        if (f.id) {
          await api.updateTask(pid, f.id, f)
          const i = this.tasks.findIndex(t => t.id === f.id)
          if (i >= 0) this.tasks.splice(i, 1, { ...this.tasks[i], ...f })
        } else {
          const res = await api.createTask(pid, f)
          this.tasks.push({ ...f, id: res.id, projectId: pid, createdBy: res.createdBy || '' })
        }
        this.form.open = false
        this.$emit('toast', { msg: f.id ? '업무를 수정했어요' : '업무를 추가했어요', type: 'ok' })
        this.$emit('refresh')
      } catch (e) {
        this.form.open = false
        this.$emit('toast', { msg: '저장 실패: ' + e.message, type: 'err' })
      }
    },
    async removeTask(tid) {
      const t = this.tasks.find(x => x.id === tid)
      if (!t) return
      try {
        await api.deleteTask(t.projectId, tid)
        this.tasks = this.tasks.filter(x => x.id !== tid)
        this.form.open = false
        this.$emit('toast', { msg: '업무를 삭제했어요', type: 'info' })
        this.$emit('refresh')
      } catch (e) { this.$emit('toast', { msg: '삭제 실패: ' + e.message, type: 'err' }) }
    },
    askDeleteTask(task) {
      this.confirm = { open: true, loading: false, title: '업무 삭제', desc: `<b>${this.escape(task.task)}</b> 업무를 삭제할까요?`, action: () => this.removeTask(task.id) }
    },
    askDeleteProject(p) {
      this.confirm = {
        open: true, loading: false, title: '프로젝트 삭제',
        desc: `<b>${this.escape(p.name)}</b> 를 삭제할까요?<br>포함된 업무도 모두 함께 삭제됩니다.`,
        action: () => { this.$emit('delete', p.id); this.projSel = 'all' },
      }
    },
    async doConfirm() {
      if (!this.confirm.action) { this.confirm.open = false; return }
      try { this.confirm.loading = true; await this.confirm.action() } finally { this.confirm = { open: false, title: '', desc: '', loading: false, action: null } }
    },
    escape(s) { return String(s || '').replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m])) },
  },
}
</script>

<style scoped>
.gb-page {
  padding: 24px 3% 32px; min-height: calc(100vh - 60px);
  background: linear-gradient(180deg, color-mix(in srgb, var(--primary) 9%, var(--bg)) 0, var(--bg) 220px) no-repeat;
  --line: color-mix(in srgb, var(--text) 8%, transparent);
  --soft: color-mix(in srgb, var(--text) 4%, transparent);
  --we: color-mix(in srgb, var(--text) 2.6%, transparent);
  --c-overdue: #f04452; --c-risk: #ff9f0a; --c-progress: #3182f6; --c-pending: #a0a7b1; --c-done: #2fb67b;
}
.gb-card {
  display: flex; flex-direction: column; height: calc(100vh - 60px - 56px); min-height: 560px;
  background: var(--bg2); border-radius: 18px; overflow: hidden;
  box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 10px 30px rgba(15,23,42,.06);
}

/* 위 */
.gb-top { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 18px 24px 10px }
.top-left { display: flex; flex-direction: column; gap: 4px; min-width: 0 }
.crumb { display: flex; align-items: center; gap: 6px; height: 20px; font-size: 12.5px; color: var(--muted) }
.crumb-back { display: inline-flex; align-items: center; gap: 3px; padding: 2px 8px 2px 5px; margin-left: -5px; border: none; border-radius: 99px; background: none; color: var(--c-progress); font-size: 12.5px; font-weight: 700; cursor: pointer; font-family: inherit }
.crumb-back:hover { background: color-mix(in srgb, var(--c-progress) 10%, transparent) }
.crumb-sep { color: var(--border2, var(--muted)); opacity: .6 }
.crumb-now { color: var(--muted) }
.pp-chip { width: 14px; height: 14px; border-radius: 4px; flex-shrink: 0 }
.pp-prog { display: inline-flex; align-items: center; gap: 7px; font-size: 13px; font-weight: 700; color: var(--text); white-space: nowrap; font-variant-numeric: tabular-nums }
.pp-prog-bar { width: 72px; height: 6px; border-radius: 99px; background: var(--line); overflow: hidden }
.pp-prog-bar i { display: block; height: 100% ; border-radius: 99px }
.gb-card.focused { box-shadow: 0 0 0 2px color-mix(in srgb, var(--pc) 45%, transparent), 0 10px 30px rgba(15,23,42,.08) }
.gb-card.focused .gb-top, .gb-card.focused .gb-tools { background: color-mix(in srgb, var(--pc) 8%, var(--bg2)) }
.gb-card .gb-top, .gb-card .gb-tools { transition: background .25s }
.gb-card { transition: box-shadow .25s }
.g-scroll { animation: gb-in .28s ease-out }
@keyframes gb-in { from { opacity: 0; transform: translateY(8px) } to { opacity: 1; transform: none } }
@media (prefers-reduced-motion: reduce) { .g-scroll { animation: none } }
.proj-pick { position: relative; display: flex; align-items: center; gap: 10px; min-width: 0 }
.pp-btn { display: inline-flex; align-items: center; gap: 8px; min-width: 0; border: none; background: none; cursor: pointer; padding: 4px 6px; margin-left: -6px; border-radius: 8px; color: var(--text); font-family: inherit }
.pp-btn:hover { background: var(--soft) }
.pp-title { font-size: 22px; font-weight: 800; letter-spacing: -.03em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 520px }
.pp-sub { font-size: 13.5px; color: var(--text-sub); white-space: nowrap }
.badge { padding: 3px 9px; border-radius: 99px; font-size: 12px; font-weight: 700; color: #fff; background: var(--c-pending); white-space: nowrap }
.b-overdue { background: var(--c-overdue) } .b-risk { background: var(--c-risk) } .b-progress { background: var(--c-progress) } .b-done { background: var(--c-done) }
.pp-menu {
  position: absolute; top: calc(100% + 6px); left: -6px; z-index: 50; width: 340px; padding: 6px;
  background: var(--bg2); border-radius: 14px; box-shadow: 0 0 0 1px var(--line), 0 16px 40px rgba(15,23,42,.16);
}
.pp-search { display: flex; align-items: center; gap: 7px; height: 36px; padding: 0 10px; margin-bottom: 4px; border-radius: 9px; background: var(--soft); color: var(--muted) }
.pp-search input { flex: 1; min-width: 0; border: none; outline: none; background: none; font-size: 14px; color: var(--text); font-family: inherit }
.pp-list { max-height: 340px; overflow-y: auto }
.pp-item { display: flex; align-items: center; gap: 10px; width: 100%; height: 40px; padding: 0 10px; border: none; border-radius: 9px; background: none; cursor: pointer; font-family: inherit; text-align: left }
.pp-item:hover { background: var(--soft) }
.pp-item.on { background: color-mix(in srgb, var(--c-progress) 10%, transparent) }
.pp-item.on .pp-name { color: var(--c-progress); font-weight: 700 }
.pp-ico { display: flex; color: var(--c-progress); width: 14px }
.pp-name { flex: 1; min-width: 0; font-size: 14.5px; font-weight: 500; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.pp-meta { font-size: 12.5px; color: var(--muted); font-weight: 600; white-space: nowrap }
.pp-div { height: 1px; background: var(--line); margin: 4px 6px }
.pp-empty { padding: 12px; font-size: 13px; color: var(--muted); text-align: center }
.t-overdue { color: var(--c-overdue) } .t-risk { color: var(--c-risk) }
.top-right { display: flex; align-items: center; gap: 14px; flex-shrink: 0 }
.btn-new { display: inline-flex; align-items: center; gap: 6px; height: 38px; padding: 0 16px; border: none; border-radius: 11px; background: var(--c-progress); color: #fff; font-size: 14px; font-weight: 700; cursor: pointer; font-family: inherit; white-space: nowrap }
.btn-new:hover { filter: brightness(1.05) }

/* 도구 줄 */
.gb-tools { display: flex; align-items: center; gap: 14px; padding: 6px 24px 12px; border-bottom: 1px solid var(--line) }
.chk { position: relative; display: inline-flex; align-items: center; gap: 8px; font-size: 13.5px; color: var(--text-sub); cursor: pointer; user-select: none; white-space: nowrap }
.chk input { position: absolute; opacity: 0; pointer-events: none }
.chk-box { width: 17px; height: 17px; border-radius: 5px; box-shadow: inset 0 0 0 1.5px color-mix(in srgb, var(--text) 22%, transparent); display: flex; align-items: center; justify-content: center }
.chk-box svg { opacity: 0 }
.chk input:checked + .chk-box { background: var(--c-progress); box-shadow: none }
.chk input:checked + .chk-box svg { opacity: 1 }
.chk input:focus-visible + .chk-box { outline: 2px solid var(--c-progress); outline-offset: 2px }
.search { display: flex; align-items: center; gap: 7px; height: 34px; width: 220px; padding: 0 11px; border-radius: 10px; background: var(--soft); color: var(--muted) }
.search input { flex: 1; min-width: 0; border: none; outline: none; background: none; font-size: 13.5px; color: var(--text); font-family: inherit }
.tools-right { display: flex; align-items: center; gap: 2px; margin-left: auto }
.tool { display: inline-flex; align-items: center; gap: 6px; height: 34px; padding: 0 10px; border: none; border-radius: 9px; background: none; color: var(--text); font-size: 13.5px; font-weight: 600; cursor: pointer; font-family: inherit; white-space: nowrap }
.tool.icon { width: 34px; padding: 0; justify-content: center }
.tool:hover:not(:disabled) { background: var(--soft) }
.tool:disabled { opacity: .3; cursor: default }
.tool.active { color: var(--c-progress); background: color-mix(in srgb, var(--c-progress) 10%, transparent) }
.sep { width: 1px; height: 18px; background: var(--line); margin: 0 6px }
.pop-wrap { position: relative }
.pop { position: absolute; top: calc(100% + 6px); right: 0; z-index: 50; padding: 8px; background: var(--bg2); border-radius: 12px; box-shadow: 0 0 0 1px var(--line), 0 14px 36px rgba(15,23,42,.16) }
.filter-pop { width: 220px }
.pop-head { padding: 6px 6px 4px; font-size: 12px; font-weight: 700; color: var(--muted) }
.pop-check { display: flex; align-items: center; gap: 8px; padding: 7px 6px; border-radius: 7px; font-size: 14px; color: var(--text); cursor: pointer }
.pop-check:hover { background: var(--soft) }
.pop-check input { width: 15px; height: 15px; accent-color: var(--c-progress) }
.pop-select { width: 100%; height: 34px; margin: 2px 0 6px; padding: 0 8px; border: none; border-radius: 8px; background: var(--soft); font-size: 13.5px; color: var(--text); font-family: inherit }
.pop-reset { width: 100%; height: 32px; border: none; border-radius: 8px; background: none; color: var(--text-sub); font-size: 13px; font-weight: 600; cursor: pointer; font-family: inherit }
.pop-reset:hover { background: var(--soft) }
.menu-pop { width: 190px; padding: 5px }

/* 본문 */
.gb-body { flex: 1; min-height: 0; display: flex }
.grid-wrap { flex: 1; min-width: 0; display: flex; flex-direction: column }
.col-left { width: 400px; flex-shrink: 0; box-sizing: border-box; border-right: 1px solid var(--line) }
.col-right { position: relative; flex: 1; min-width: 0; overflow: hidden }
.g-row { display: flex; position: relative }

.g-header { height: 62px; border-bottom: 1px solid var(--line); flex-shrink: 0 }
.head-left { display: flex; align-items: flex-end; gap: 10px; padding: 0 16px 10px 14px; font-size: 12.5px; color: var(--muted); font-weight: 600 }
.collapse-all { width: 24px; height: 24px; margin-bottom: -4px; border: none; border-radius: 6px; background: none; color: var(--muted); cursor: pointer; display: flex; align-items: center; justify-content: center }
.collapse-all:hover { background: var(--soft); color: var(--text) }
.h-title { flex: 1 }
.h-dur, .dur { width: 54px; text-align: right; flex-shrink: 0 }
.h-pct, .pct { width: 82px; flex-shrink: 0; display: inline-flex; align-items: center; justify-content: flex-end; gap: 8px }
.months { position: relative; height: 30px }
.months span { position: absolute; top: 9px; padding-left: 6px; font-size: 13px; font-weight: 700; color: var(--text); white-space: nowrap }
.days { position: relative; height: 32px }
.day { position: absolute; top: 0; height: 100%; display: flex; align-items: center; justify-content: center; gap: 4px; font-size: 12.5px; color: var(--text-sub); white-space: nowrap }
.day em { font-style: normal; color: var(--muted); font-size: 11.5px }
.day b { font-weight: 600; font-variant-numeric: tabular-nums }
.day.we b, .day.we em { color: var(--muted) }
.day.today b { min-width: 24px; height: 24px; line-height: 24px; border-radius: 99px; background: var(--text); color: var(--bg2); text-align: center; padding: 0 2px; box-sizing: border-box }

.g-scroll { position: relative; flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden; padding-bottom: 24px }
.g-inner { position: relative; min-height: 100% }
.bg-cols { position: absolute; top: 0; left: 0; right: 0; bottom: 0; display: flex; pointer-events: none }
.bg-cols .col-right { height: 100% }
.we-col { position: absolute; top: 0; bottom: 0; background: var(--we) }
.today-line { position: absolute; top: 0; bottom: 0; width: 1.5px; margin-left: -.75px; background: var(--text); opacity: .35; z-index: 1 }
.sk-row { height: 40px }
.sk-row.sk-sec { height: 42px; margin-top: 8px }
.sk-row.sk-sec .sk-left { background: color-mix(in srgb, var(--text) 3.5%, var(--bg2)) }
.sk-left { display: flex; align-items: center; gap: 12px; padding: 0 16px 0 40px }
.sk-row.sk-sec .sk-left { padding-left: 14px }
.sk { display: block; border-radius: 99px; background: linear-gradient(90deg, var(--soft) 0%, color-mix(in srgb, var(--text) 8%, transparent) 50%, var(--soft) 100%); background-size: 200% 100%; animation: sk-shine 1.2s ease-in-out infinite }
.sk-dot { width: 16px; height: 16px; flex-shrink: 0 }
.sk-text { height: 12px }
.sk-num { width: 36px; height: 12px; margin-left: auto }
.sk-bar { position: absolute; top: 9px; height: 22px }
.sk-row.sk-sec .sk-bar { top: 18px; height: 6px }
@keyframes sk-shine { from { background-position: 200% 0 } to { background-position: -200% 0 } }
.g-empty { position: relative; padding: 60px 20px; text-align: center; font-size: 14px; color: var(--muted) }

/* 묶음 줄 */
.sec-row { height: 42px; margin-top: 8px }
.sec-left { display: flex; align-items: center; gap: 10px; padding: 0 16px 0 14px; cursor: pointer; user-select: none; background: color-mix(in srgb, var(--text) 3.5%, var(--bg2)) }
.sec-left:hover .sec-name { color: var(--c-progress) }
.chev { display: flex; width: 16px; color: var(--muted); transition: transform .15s }
.chev.shut { transform: rotate(-90deg) }
.sec-name { flex: 1; min-width: 0; font-size: 14.5px; font-weight: 700; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.sec-open { width: 22px; height: 22px; border: none; border-radius: 6px; background: none; color: var(--muted); cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0 }
.sec-open:hover { background: var(--line); color: var(--text) }
.strong { font-weight: 700; color: var(--text) !important }
.dur { font-size: 13.5px; color: var(--text-sub) }
.pct { font-size: 13.5px; color: var(--text-sub); font-variant-numeric: tabular-nums }
.pct :deep(.ring) { color: var(--text) }
.sum-bar { position: absolute; top: 50%; height: 6px; margin-top: -3px; border-radius: 99px; background: color-mix(in srgb, var(--text) 18%, transparent) }
.sum-label { position: absolute; top: 50%; transform: translateY(-50%); font-size: 12.5px; color: var(--muted); white-space: nowrap }

/* 업무 줄 */
.task-row { height: 40px }
.task-row:hover > .col-left, .task-row.hl > .col-left { background: color-mix(in srgb, var(--c-progress) 5%, transparent) }
.task-row:hover > .col-right, .task-row.hl > .col-right { background: color-mix(in srgb, var(--c-progress) 4%, transparent) }
.task-left { display: flex; align-items: center; gap: 10px; padding: 0 16px 0 40px; cursor: default }
.done-btn { width: 17px; height: 17px; flex-shrink: 0; border-radius: 50%; border: 1.5px solid color-mix(in srgb, var(--text) 25%, transparent); background: none; cursor: pointer; padding: 0; display: flex; align-items: center; justify-content: center }
.done-btn:hover { border-color: var(--c-done) }
.done-btn.on { background: var(--c-done); border-color: var(--c-done) }
.done-btn.locked { cursor: not-allowed; border-style: dashed }
.done-btn.locked:hover { border-color: color-mix(in srgb, var(--text) 25%, transparent) }
.pct-btn { border: none; background: none; padding: 3px 4px; margin-right: -4px; border-radius: 7px; cursor: pointer; font-family: inherit }
.pct-btn:hover:not(.locked) { background: color-mix(in srgb, var(--c-progress) 9%, transparent); color: var(--c-progress) }
.pct-btn.locked { cursor: not-allowed }
.m-item.disabled { color: var(--muted); cursor: not-allowed }
.m-item.disabled:hover { background: none }
.m-lock { margin-left: auto; font-size: 11px; font-weight: 700; padding: 1px 6px; border-radius: 5px; background: var(--soft); color: var(--muted) }
.t-name { flex: 1; min-width: 0; font-size: 14px; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.t-name.done { color: var(--muted); text-decoration: line-through; text-decoration-color: color-mix(in srgb, var(--text) 25%, transparent) }
.t-group { font-size: 11.5px; color: var(--muted); padding: 2px 7px; border-radius: 6px; background: var(--soft); white-space: nowrap; max-width: 80px; overflow: hidden; text-overflow: ellipsis }

/* 막대 */
.bar {
  --c: var(--c-progress);
  position: absolute; top: 6px; height: 28px; z-index: 2; touch-action: none;
  display: flex; align-items: center; gap: 7px; padding: 0 10px 0 4px; box-sizing: border-box;
  border-radius: 99px; overflow: hidden; cursor: grab; user-select: none;
  background: color-mix(in srgb, var(--c) 22%, var(--bg2));
  transition: box-shadow .15s;
}
.bar:hover { box-shadow: 0 2px 10px color-mix(in srgb, var(--c) 40%, transparent) }
.task-row.dragging .bar { cursor: grabbing; box-shadow: 0 6px 18px color-mix(in srgb, var(--c) 45%, transparent); z-index: 5 }
.bar.clipL { border-top-left-radius: 6px; border-bottom-left-radius: 6px }
.bar.clipR { border-top-right-radius: 6px; border-bottom-right-radius: 6px }
.bar.saving { opacity: .7 }
.bar-fill { position: absolute; top: 0; bottom: 0; left: 0; background: color-mix(in srgb, var(--c) 48%, var(--bg2)) }
.bar.solid { background: var(--c) }
.bar.solid .bar-fill { display: none }
.bar-av, .bar-check {
  position: relative; z-index: 1; width: 20px; height: 20px; flex-shrink: 0; border-radius: 50%;
  display: flex; align-items: center; justify-content: center; font-size: 9px; font-weight: 700; color: #fff;
  box-shadow: 0 0 0 2px #fff;
}
.bar-check { background: #fff; color: var(--c) }
.bar-label { position: relative; z-index: 1; flex: 1; min-width: 0; font-size: 13px; font-weight: 600; color: color-mix(in srgb, var(--c) 45%, var(--text)); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.bar.solid .bar-label { color: #fff }
.grip { position: absolute; top: 0; bottom: 0; width: 10px; z-index: 3; cursor: ew-resize }
.grip.l { left: 0 } .grip.r { right: 0 }
.grip::after { content: ''; position: absolute; top: 8px; bottom: 8px; width: 2px; border-radius: 1px; background: color-mix(in srgb, var(--c) 50%, var(--text)); opacity: 0; transition: opacity .15s }
.grip.l::after { left: 4px } .grip.r::after { right: 4px }
.bar:hover .grip::after { opacity: 1 }
.bar.solid .grip::after { background: rgba(255,255,255,.9) }
.drag-tip { position: absolute; top: 50%; transform: translateY(-50%); z-index: 6; padding: 3px 8px; border-radius: 6px; background: var(--text); color: var(--bg2); font-size: 12px; font-weight: 600; white-space: nowrap; pointer-events: none }
.out { position: absolute; top: 50%; transform: translateY(-50%); height: 26px; padding: 0 10px; border: none; border-radius: 99px; background: var(--soft); color: var(--text-sub); font-size: 12.5px; cursor: pointer; font-family: inherit }
.out:hover { background: var(--line) }
.out-left { left: 6px } .out-right { right: 6px }
.out-none { left: 6px }

/* + 업무 */
.add-row { height: 36px }
.add-left { display: flex; align-items: center; gap: 14px; padding-left: 40px }
.add-btn { display: inline-flex; align-items: center; gap: 5px; border: none; background: none; color: var(--muted); font-size: 13.5px; cursor: pointer; font-family: inherit; padding: 4px 2px; border-radius: 6px }
.add-btn:hover { color: var(--c-progress) }

/* 메뉴 */
.ctx { position: fixed; z-index: 600; width: 210px; padding: 5px; background: var(--bg2); border-radius: 12px; box-shadow: 0 0 0 1px var(--line), 0 18px 40px rgba(15,23,42,.18) }
.m-item { position: relative; display: flex; align-items: center; gap: 10px; width: 100%; height: 36px; padding: 0 10px; border: none; border-radius: 8px; background: none; color: var(--text); font-size: 14px; cursor: pointer; font-family: inherit; text-align: left; box-sizing: border-box }
.m-item:hover, .m-item.open { background: var(--soft) }
.m-item.danger { color: var(--c-overdue) }
.m-ico { display: flex; width: 16px; color: var(--text-sub) }
.m-item.danger .m-ico { color: var(--c-overdue) }
.m-arrow { margin-left: auto; color: var(--muted) }
.m-div { height: 1px; background: var(--line); margin: 4px 6px }
.sub { position: absolute; top: -5px; left: calc(100% + 6px); padding: 5px; background: var(--bg2); border-radius: 12px; box-shadow: 0 0 0 1px var(--line), 0 18px 40px rgba(15,23,42,.18); cursor: default }
.sub.left { left: auto; right: calc(100% + 6px) }
.sub.up { top: auto; bottom: -5px }
.color-sub { display: grid; grid-template-columns: repeat(4, 28px); gap: 6px; padding: 10px; width: max-content }
.sw { width: 28px; height: 28px; border: none; border-radius: 50%; cursor: pointer; padding: 0 }
.sw.on { box-shadow: 0 0 0 2px var(--bg2), 0 0 0 4px var(--text) }
.sw.auto { grid-column: span 2; width: auto; border-radius: 99px; background: var(--soft); color: var(--text); font-size: 12px; font-weight: 600; font-family: inherit }
.prog-sub { display: grid; grid-template-columns: repeat(4, 50px); gap: 4px; padding: 8px; width: max-content }
.p-item { display: block; width: 100%; height: 32px; padding: 0; border: none; border-radius: 8px; background: var(--soft); text-align: center; font-size: 13.5px; color: var(--text); cursor: pointer; font-family: inherit; font-variant-numeric: tabular-nums }
.p-item:hover { background: var(--soft) }
.p-item.on { background: var(--c-progress); color: #fff; font-weight: 700 }
.p-item:hover:not(.on) { background: color-mix(in srgb, var(--c-progress) 12%, transparent); color: var(--c-progress) }

.sdot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; background: var(--c-pending); display: inline-block }
.d-overdue { background: var(--c-overdue) } .d-risk { background: var(--c-risk) } .d-progress { background: var(--c-progress) } .d-done { background: var(--c-done) }

@media (max-width: 1100px) {
  .col-left { width: 300px }
  .h-dur, .dur { display: none }
}
@media (max-width: 760px) {
  .gb-page { padding: 12px 8px 20px }
  .gb-card { height: auto; min-height: calc(100vh - 100px) }
  .gb-top { flex-wrap: wrap; padding: 14px 14px 6px }
  .pp-title { font-size: 19px; max-width: 70vw }
  .pp-sub, .people, .pp-prog { display: none }
  .gb-tools { flex-wrap: wrap; padding: 6px 14px 10px; gap: 8px }
  .search { flex: 1; width: auto }
  .tools-right { width: 100%; margin-left: 0; flex-wrap: wrap }
  .tool:not(.keep) span { display: none }
  .tool { padding: 0 8px }
  .col-left { width: 140px }
  .h-title { white-space: nowrap }
  .h-pct, .pct { display: none }
  .task-left { padding-left: 14px }
  .add-left { padding-left: 14px }
  .pct { width: 46px }
  .pct :deep(.ring), .t-group { display: none }
  .pp-menu { width: calc(100vw - 40px) }
}
</style>
