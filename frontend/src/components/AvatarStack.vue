<template>
  <span class="av-stack" :title="people.join(', ')">
    <span v-for="(p, i) in shown" :key="p + i" class="av" :style="{ background: color(p), width: size + 'px', height: size + 'px', fontSize: Math.round(size * .42) + 'px', marginLeft: i ? '-6px' : 0 }">{{ ini(p) }}</span>
    <span v-if="extra && !hideMore" class="av-more">+{{ extra }}</span>
    <span v-if="showName && people.length === 1" class="av-name">{{ people[0] }}</span>
    <span v-if="!people.length && emptyText" class="av-empty">{{ emptyText }}</span>
  </span>
</template>

<script>
import { splitPeople, avatarColor, initials } from '../wbsKit.js'
export default {
  name: 'AvatarStack',
  props: {
    value: { type: String, default: '' },
    max: { type: Number, default: 2 },
    size: { type: Number, default: 24 },
    showName: { type: Boolean, default: false },
    emptyText: { type: String, default: '' },
    hideMore: { type: Boolean, default: false },
  },
  computed: {
    people() { return splitPeople(this.value) },
    shown() { return this.people.slice(0, this.max) },
    extra() { return Math.max(0, this.people.length - this.max) },
  },
  methods: { color: avatarColor, ini: initials },
}
</script>

<style scoped>
.av-stack { display: inline-flex; align-items: center; min-width: 0; vertical-align: middle }
.av {
  display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
  border-radius: 50%; color: #fff; font-weight: 700; letter-spacing: -.03em;
  border: 2px solid var(--bg2); box-sizing: content-box; line-height: 1;
}
.av-more { margin-left: 5px; font-size: 12px; font-weight: 600; color: var(--text-sub) }
.av-name { margin-left: 7px; font-size: 13px; font-weight: 500; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.av-empty { font-size: 12.5px; color: var(--muted) }
</style>
