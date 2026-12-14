<template>
  <div class="ov">
    <div class="metrics">
      <div class="mc"><div class="mc-l">전체 업무</div><div class="mc-v">{{ tasks.length }}</div></div>
      <div class="mc"><div class="mc-l">전체 진행률</div><div class="mc-v blue">{{ overall }}%</div>
        <div class="mc-bar"><div :style="{ width: overall + '%' }"></div></div></div>
      <div class="mc"><div class="mc-l">진행중</div><div class="mc-v blue">{{ cnt.progress }}</div></div>
      <div class="mc"><div class="mc-l">마감 임박 <small>7일 이내</small></div><div class="mc-v yellow">{{ cnt.risk }}</div></div>
      <div class="mc"><div class="mc-l">지연</div><div class="mc-v red">{{ cnt.overdue }}</div></div>
      <div class="mc"><div class="mc-l">완료</div><div class="mc-v green">{{ cnt.done }}</div></div>
    </div>

    <div class="cols">
      <section class="panel">
        <div class="p-title">항목별 진행률</div>
        <div v-if="!groups.length" class="empty">업무가 없습니다</div>
        <div v-for="g in groups" :key="g.name" class="g-line">
          <div class="g-top">
            <span class="g-name"><i :style="{ background: g.color }"></i>{{ g.name }}</span>
            <span class="g-meta">{{ g.done }}/{{ g.total }} 완료 · <b>{{ g.progress }}%</b></span>
          </div>
          <div class="g-bar"><div :style="{ width: g.progress + '%', background: g.color }"></div></div>
          <div class="g-range">{{ g.start || '-' }} ~ {{ g.end || '-' }}</div>
        </div>
      </section>

      <div class="stack">
        <section class="panel">
          <div class="p-title">지연된 업무 <span class="red">{{ overdueList.length }}</span></div>
          <div v-if="!overdueList.length" class="empty">지연된 업무가 없습니다</div>
          <div v-for="t in overdueList" :key="t.id" class="t-line" @click="$emit('edit', t)">
            <span class="t-name">{{ t.task }}</span>
            <avatar-stack :value="t.assignee" :size="20" />
            <span class="t-due red">{{ -diffDays(t.endDate) }}일 지남</span>
          </div>
        </section>
        <section class="panel">
          <div class="p-title">2주 안에 끝나야 할 업무 <span class="yellow">{{ upcoming.length }}</span></div>
          <div v-if="!upcoming.length" class="empty">예정된 마감이 없습니다</div>
          <div v-for="t in upcoming" :key="t.id" class="t-line" @click="$emit('edit', t)">
            <span class="t-name">{{ t.task }}</span>
            <avatar-stack :value="t.assignee" :size="20" />
            <span class="t-due" :class="{ yellow: diffDays(t.endDate) <= 7 }">{{ diffDays(t.endDate) === 0 ? '오늘' : 'D-' + diffDays(t.endDate) }}</span>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<script>
import { getStatus, diffDays } from '../utils.js'
import { groupColorMap } from '../wbsKit.js'
import AvatarStack from './AvatarStack.vue'

export default {
  name: 'WBSOverview',
  components: { AvatarStack },
  props: { tasks: { type: Array, default: () => [] } },
  emits: ['edit'],
  computed: {
    cnt() {
      const c = { pending: 0, progress: 0, risk: 0, overdue: 0, done: 0 }
      this.tasks.forEach(t => { c[getStatus(t)]++ })
      return c
    },
    overall() {
      if (!this.tasks.length) return 0
      return Math.round(this.tasks.reduce((s, t) => s + (t.progress || 0), 0) / this.tasks.length)
    },
    groups() {
      const colors = groupColorMap(this.tasks)
      return Object.keys(colors).map(name => {
        const list = this.tasks.filter(t => (t.group || '미분류') === name)
        const s = list.map(t => t.startDate).filter(Boolean).sort()
        const e = list.map(t => t.endDate).filter(Boolean).sort()
        return {
          name, color: colors[name], total: list.length,
          done: list.filter(t => getStatus(t) === 'done').length,
          progress: Math.round(list.reduce((a, t) => a + (t.progress || 0), 0) / list.length),
          start: s[0], end: e[e.length - 1],
        }
      })
    },
    overdueList() {
      return this.tasks.filter(t => getStatus(t) === 'overdue').sort((a, b) => a.endDate.localeCompare(b.endDate))
    },
    upcoming() {
      return this.tasks.filter(t => {
        if (!t.endDate || (t.progress || 0) >= 100) return false
        const d = diffDays(t.endDate)
        return d >= 0 && d <= 14
      }).sort((a, b) => a.endDate.localeCompare(b.endDate))
    },
  },
  methods: { diffDays },
}
</script>

<style scoped>
.ov { display: flex; flex-direction: column; gap: 14px }
.metrics { display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px }
.mc { background: var(--bg2); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px }
.mc-l { font-size: 13px; color: var(--text-sub); font-weight: 600; margin-bottom: 6px }
.mc-l small { font-size: 11.5px; color: var(--muted); font-weight: 500 }
.mc-v { font-size: 24px; font-weight: 800; color: var(--text); letter-spacing: -.02em }
.mc-bar { height: 5px; background: var(--bg4); border-radius: 99px; overflow: hidden; margin-top: 8px }
.mc-bar div { height: 100%; background: var(--primary); border-radius: 99px }
.blue { color: var(--primary) } .yellow { color: var(--yellow) } .red { color: var(--red) } .green { color: var(--green) }
.cols { display: grid; grid-template-columns: 1.1fr 1fr; gap: 14px; align-items: start }
.stack { display: flex; flex-direction: column; gap: 14px }
.panel { background: var(--bg2); border: 1px solid var(--border); border-radius: 12px; padding: 18px 20px }
.p-title { font-size: 15px; font-weight: 800; color: var(--text); margin-bottom: 14px; letter-spacing: -.01em }
.p-title span { margin-left: 4px }
.empty { font-size: 13px; color: var(--muted); padding: 10px 0 }
.g-line { padding: 10px 0; border-top: 1px solid var(--border) }
.g-line:first-of-type { border-top: none; padding-top: 0 }
.g-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 7px }
.g-name { display: inline-flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 700; color: var(--text) }
.g-name i { width: 10px; height: 10px; border-radius: 3px }
.g-meta { font-size: 12.5px; color: var(--text-sub) }
.g-meta b { color: var(--text) }
.g-bar { height: 8px; background: var(--bg4); border-radius: 99px; overflow: hidden }
.g-bar div { height: 100%; border-radius: 99px }
.g-range { font-size: 12px; color: var(--muted); margin-top: 6px; font-family: 'JetBrains Mono', monospace }
.t-line { display: flex; align-items: center; gap: 10px; padding: 9px 0; border-top: 1px solid var(--border); cursor: pointer }
.t-line:hover .t-name { color: var(--primary) }
.t-name { flex: 1; min-width: 0; font-size: 14px; font-weight: 500; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.t-due { font-size: 12.5px; font-weight: 700; color: var(--text-sub); white-space: nowrap; min-width: 56px; text-align: right }
@media (max-width: 1100px) { .metrics { grid-template-columns: repeat(3, 1fr) } .cols { grid-template-columns: 1fr } }
</style>
