<template>
  <div class="board">
    <div v-for="col in columns" :key="col.key" class="col">
      <div class="col-head">
        <i class="col-dot" :class="'d-' + col.key"></i>
        <span class="col-title">{{ col.label }}</span>
        <span class="col-cnt">{{ col.items.length }}</span>
      </div>
      <div class="col-body">
        <div v-if="!col.items.length" class="col-empty">없음</div>
        <div v-for="t in col.items" :key="t.id" class="card" :style="{ '--c': colors[t.group || '미분류'] }" @click="$emit('edit', t)">
          <div class="card-top">
            <span class="grp">{{ t.group || '미분류' }}</span>
            <span v-if="t.priority" class="pri" :class="priorityCls(t.priority)">{{ t.priority }}</span>
          </div>
          <div class="card-title">{{ t.task }}</div>
          <div class="card-prog">
            <div class="pbar"><div class="pfill" :style="{ width: (t.progress || 0) + '%' }"></div></div>
            <span>{{ t.progress || 0 }}%</span>
          </div>
          <div class="card-foot">
            <avatar-stack :value="t.assignee" :size="22" :max="3" empty-text="미지정" />
            <span class="due" :class="'due-' + col.key">{{ dueText(t) }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { getStatus, diffDays } from '../utils.js'
import { groupColorMap } from '../wbsKit.js'
import AvatarStack from './AvatarStack.vue'

const COLS = [
  { key: 'pending',  label: '대기' },
  { key: 'progress', label: '진행중' },
  { key: 'risk',     label: '마감 임박' },
  { key: 'overdue',  label: '지연' },
  { key: 'done',     label: '완료' },
  { key: 'hold',     label: '보류' },
]

export default {
  name: 'WBSBoard',
  components: { AvatarStack },
  props: { tasks: { type: Array, default: () => [] } },
  emits: ['edit'],
  computed: {
    colors() { return groupColorMap(this.tasks) },
    columns() {
      return COLS.map(c => ({
        ...c,
        items: this.tasks.filter(t => getStatus(t) === c.key)
          .sort((a, b) => (a.endDate || '9999').localeCompare(b.endDate || '9999')),
      }))
    },
  },
  methods: {
    dueText(t) {
      if (!t.endDate) return '마감일 없음'
      const d = diffDays(t.endDate)
      const md = t.endDate.slice(5).replace('-', '/')
      if ((t.progress || 0) >= 100) return md + ' 완료'
      if (d < 0) return `${md} · ${-d}일 지남`
      if (d === 0) return `${md} · 오늘 마감`
      return `${md} · D-${d}`
    },
    priorityCls(p) {
      const s = String(p || '')
      if (/특급|긴급/.test(s)) return 'pri-urgent'
      if (/고급|상/.test(s)) return 'pri-high'
      if (/중급|중/.test(s)) return 'pri-mid'
      if (/하급|하/.test(s)) return 'pri-low'
      return 'pri-default'
    },
  },
}
</script>

<style scoped>
.board { display: grid; grid-template-columns: repeat(6, minmax(200px, 1fr)); gap: 12px; align-items: start; overflow-x: auto; padding-bottom: 4px }
.col { background: var(--bg3); border-radius: 12px; padding: 12px; display: flex; flex-direction: column; max-height: calc(100vh - 250px) }
.col-head { display: flex; align-items: center; gap: 8px; padding: 2px 4px 12px }
.col-dot { width: 9px; height: 9px; border-radius: 50% }
.d-pending { background: var(--faint) } .d-progress { background: var(--primary) } .d-risk { background: var(--yellow) }
.d-overdue { background: var(--red) } .d-done { background: var(--green) } .d-hold { background: var(--text-sub) }
.col-title { font-size: 14px; font-weight: 800; color: var(--text) }
.col-cnt { font-size: 13px; font-weight: 700; color: var(--muted) }
.col-body { display: flex; flex-direction: column; gap: 8px; overflow-y: auto }
.col-empty { text-align: center; font-size: 13px; color: var(--muted); padding: 18px 0 }
.card {
  background: var(--bg2); border: 1px solid var(--border); border-left: 4px solid var(--c);
  border-radius: 10px; padding: 12px 13px; cursor: pointer; transition: box-shadow .15s, transform .15s;
}
.card:hover { box-shadow: 0 4px 14px rgba(15,23,42,.08); transform: translateY(-1px) }
.card-top { display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 6px }
.grp { font-size: 12px; font-weight: 700; color: var(--c) }
.pri { padding: 1px 7px; border-radius: 5px; font-size: 11.5px; font-weight: 700 }
.pri-urgent { background: var(--red-dim); color: var(--red) } .pri-high { background: var(--yellow-dim); color: var(--yellow) }
.pri-mid { background: var(--primary-dim); color: var(--primary) } .pri-low { background: var(--green-dim); color: var(--green) }
.pri-default { background: var(--bg4); color: var(--text-sub) }
.card-title { font-size: 14px; font-weight: 600; color: var(--text); line-height: 1.45; word-break: keep-all; margin-bottom: 10px }
.card-prog { display: flex; align-items: center; gap: 8px; margin-bottom: 10px }
.card-prog span { font-size: 12px; font-weight: 700; color: var(--text-sub); font-family: 'JetBrains Mono', monospace }
.pbar { flex: 1; height: 5px; border-radius: 99px; background: var(--bg4); overflow: hidden }
.pfill { height: 100%; background: var(--c); border-radius: 99px }
.card-foot { display: flex; align-items: center; justify-content: space-between; gap: 8px }
.due { font-size: 12px; font-weight: 600; color: var(--muted); white-space: nowrap }
.due-overdue { color: var(--red) } .due-risk { color: var(--yellow) }
</style>
