<template>
  <div class="wl">
    <div class="wl-top">
      <span class="wl-desc">담당자별로 주마다 몇 개의 업무가 겹치는지 보여줍니다. 칸이 진할수록 바쁜 주입니다.</span>
      <div class="wl-nav">
        <button class="nav-btn" @click="offset -= 4" aria-label="이전 4주">‹</button>
        <button class="tb-btn" @click="offset = 0">이번 주</button>
        <button class="nav-btn" @click="offset += 4" aria-label="다음 4주">›</button>
      </div>
    </div>

    <div v-if="!rows.length" class="state">담당자가 지정된 업무가 없습니다</div>
    <div v-else class="wl-table-wrap">
      <table class="wl-table">
        <colgroup><col style="width:180px"><col style="width:200px"><col v-for="w in weeks" :key="'c' + w.key"></colgroup>
        <thead>
          <tr>
            <th>담당자</th>
            <th>업무 현황</th>
            <th v-for="w in weeks" :key="w.key" class="c" :class="{ now: w.now }">{{ w.label }}<small>{{ w.range }}</small></th>
          </tr>
        </thead>
        <tbody>
          <template v-for="r in rows" :key="r.name">
            <tr class="p-row" @click="toggle(r.name)">
              <td><avatar-stack :value="r.name" :size="26" show-name /></td>
              <td>
                <div class="counts">
                  <span class="cnt">{{ r.total }}건</span>
                  <span v-if="r.overdue" class="tag t-over">지연 {{ r.overdue }}</span>
                  <span v-if="r.risk" class="tag t-risk">임박 {{ r.risk }}</span>
                  <span v-if="r.done" class="tag t-done">완료 {{ r.done }}</span>
                </div>
              </td>
              <td v-for="(n, i) in r.load" :key="i" class="c">
                <span class="heat" :class="heatCls(n)" :title="r.weekTasks[i].join('\n')">{{ n || '' }}</span>
              </td>
            </tr>
            <tr v-if="open.includes(r.name)" class="sub-row">
              <td colspan="2"></td>
              <td :colspan="weeks.length">
                <div class="task-list">
                  <span v-for="t in r.tasks" :key="t.id" class="t-chip" :class="'tc-' + getStatus(t)" @click.stop="$emit('edit', t)">
                    {{ t.task }}<small>{{ (t.endDate || '').slice(5).replace('-', '/') }}</small>
                  </span>
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script>
import { getStatus, today } from '../utils.js'
import { splitPeople } from '../wbsKit.js'
import AvatarStack from './AvatarStack.vue'

const pad = n => String(n).padStart(2, '0')
const keyOf = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
const addDays = (d, n) => { const r = new Date(d); r.setDate(r.getDate() + n); return r }
const WEEKS = 8

export default {
  name: 'WBSWorkload',
  components: { AvatarStack },
  props: { tasks: { type: Array, default: () => [] } },
  emits: ['edit'],
  data() { return { offset: 0, open: [] } },
  computed: {
    weeks() {
      const t = new Date(today() + 'T00:00:00')
      const monday = addDays(t, -((t.getDay() + 6) % 7) + this.offset * 7)
      return Array.from({ length: WEEKS }, (_, i) => {
        const s = addDays(monday, i * 7), e = addDays(s, 6)
        return {
          key: keyOf(s), from: keyOf(s), to: keyOf(e), now: this.offset === 0 && i === 0,
          label: `${s.getMonth() + 1}월 ${Math.ceil(s.getDate() / 7)}주`,
          range: `${s.getMonth() + 1}/${s.getDate()}~${e.getMonth() + 1}/${e.getDate()}`,
        }
      })
    },
    rows() {
      const map = {}
      this.tasks.forEach(t => splitPeople(t.assignee).forEach(n => { (map[n] = map[n] || []).push(t) }))
      return Object.keys(map).map(name => {
        const list = map[name].slice().sort((a, b) => (a.endDate || '9').localeCompare(b.endDate || '9'))
        const active = list.filter(t => getStatus(t) !== 'done')
        const weekTasks = this.weeks.map(w => active.filter(t => {
          const s = t.startDate || t.endDate, e = t.endDate || t.startDate
          return s && s <= w.to && e >= w.from
        }).map(t => t.task))
        return {
          name, tasks: list, total: list.length,
          overdue: list.filter(t => getStatus(t) === 'overdue').length,
          risk: list.filter(t => getStatus(t) === 'risk').length,
          done: list.filter(t => getStatus(t) === 'done').length,
          load: weekTasks.map(x => x.length), weekTasks,
        }
      }).sort((a, b) => b.load.reduce((s, n) => s + n, 0) - a.load.reduce((s, n) => s + n, 0) || a.name.localeCompare(b.name, 'ko'))
    },
  },
  methods: {
    getStatus,
    toggle(n) { this.open = this.open.includes(n) ? this.open.filter(x => x !== n) : [...this.open, n] },
    heatCls(n) { return n === 0 ? 'h0' : n === 1 ? 'h1' : n === 2 ? 'h2' : n <= 4 ? 'h3' : 'h4' },
  },
}
</script>

<style scoped>
.wl { display: flex; flex-direction: column; gap: 12px }
.wl-top { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap }
.wl-desc { font-size: 13px; color: var(--text-sub) }
.wl-nav { display: flex; align-items: center; gap: 6px }
.nav-btn { width: 32px; height: 32px; border: 1px solid var(--border2); border-radius: 8px; background: var(--bg2); font-size: 18px; color: var(--text); cursor: pointer; font-family: inherit }
.tb-btn { padding: 7px 13px; border: 1px solid var(--border2); border-radius: 8px; background: var(--bg2); font-size: 13px; font-weight: 600; color: var(--text); cursor: pointer; font-family: inherit }
.nav-btn:hover, .tb-btn:hover { background: var(--bg3) }
.state { padding: 60px; text-align: center; font-size: 13px; color: var(--muted); background: var(--bg2); border: 1px solid var(--border); border-radius: 12px }
.wl-table-wrap { background: var(--bg2); border: 1px solid var(--border); border-radius: 12px; overflow: auto; max-height: calc(100vh - 260px) }
.wl-table { width: 100%; border-collapse: collapse; table-layout: fixed; min-width: 900px }
.wl-table th {
  position: sticky; top: 0; z-index: 1; background: var(--bg3); padding: 9px 12px; text-align: left;
  font-size: 12.5px; font-weight: 700; color: var(--text-sub); border-bottom: 1px solid var(--border2); white-space: nowrap;
}
.wl-table th small { display: block; font-size: 11px; font-weight: 500; color: var(--muted); margin-top: 2px }
.wl-table th.now { color: var(--primary) }
.wl-table .c { text-align: center }
.wl-table td { padding: 8px 12px; border-bottom: 1px solid var(--border); font-size: 13.5px; color: var(--text); vertical-align: middle }
.p-row { cursor: pointer }
.p-row:hover { background: var(--primary-dim) }
.counts { display: flex; align-items: center; gap: 5px; flex-wrap: wrap }
.cnt { font-weight: 700; margin-right: 2px }
.tag { padding: 2px 7px; border-radius: 5px; font-size: 11.5px; font-weight: 700 }
.t-over { background: var(--red-dim); color: var(--red) } .t-risk { background: var(--yellow-dim); color: var(--yellow) }
.t-done { background: var(--green-dim); color: var(--green) }
.heat { display: inline-flex; align-items: center; justify-content: center; width: 100%; max-width: 72px; height: 28px; border-radius: 6px; font-size: 13px; font-weight: 800 }
.h0 { background: var(--bg3) }
.h1 { background: color-mix(in srgb, var(--primary) 18%, var(--bg2)); color: var(--primary) }
.h2 { background: color-mix(in srgb, var(--primary) 40%, var(--bg2)); color: #fff }
.h3 { background: color-mix(in srgb, var(--primary) 70%, var(--bg2)); color: #fff }
.h4 { background: var(--red); color: #fff }
.sub-row td { background: var(--bg3); padding: 10px 12px }
.task-list { display: flex; flex-wrap: wrap; gap: 6px }
.t-chip { display: inline-flex; align-items: center; gap: 6px; padding: 5px 10px; border-radius: 7px; background: var(--bg2); border: 1px solid var(--border); font-size: 13px; font-weight: 500; cursor: pointer }
.t-chip small { font-size: 11.5px; color: var(--muted); font-family: 'JetBrains Mono', monospace }
.t-chip:hover { border-color: var(--primary) }
.tc-overdue { border-color: var(--red-dim); color: var(--red) } .tc-done { opacity: .6 }
</style>
