<template>
  <transition name="cm-fade">
    <div v-if="open" class="cm-overlay" @click.self="onCancel">
      <div class="cm-box">
        <div class="cm-icon" :class="'cmi-' + variant">
          <svg v-if="variant==='danger'"  width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
          <svg v-else-if="variant==='warn'" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
          <svg v-else                       width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>
        </div>
        <div class="cm-title">{{ title }}</div>
        <div class="cm-desc" v-if="description" v-html="description"></div>
        <div class="cm-actions">
          <button class="cm-btn cm-ghost" @click="onCancel" :disabled="loading">
            {{ cancelText }}
          </button>
          <button class="cm-btn" :class="confirmBtnCls" @click="onConfirm" :disabled="loading">
            <span v-if="loading" class="cm-spin"></span>
            <span>{{ loading ? (loadingText || '처리 중...') : confirmText }}</span>
          </button>
        </div>
      </div>
    </div>
  </transition>
</template>

<script>
export default {
  name: 'ConfirmModal',
  props: {
    open:         { type: Boolean, default: false },
    title:        { type: String, default: '확인' },
    description:  { type: String, default: '' },
    confirmText:  { type: String, default: '확인' },
    cancelText:   { type: String, default: '취소' },
    loadingText:  { type: String, default: '' },
    variant:      { type: String, default: 'default' },  // 'danger' | 'warn' | 'default'
    loading:      { type: Boolean, default: false },
  },
  emits: ['confirm', 'cancel'],
  computed: {
    confirmBtnCls() {
      return this.variant === 'danger' ? 'cm-danger'
           : this.variant === 'warn'   ? 'cm-warn'
           : 'cm-primary'
    },
  },
  watch: {
    open(v) {
      if (v) document.addEventListener('keydown', this.onKey)
      else   document.removeEventListener('keydown', this.onKey)
    },
  },
  beforeUnmount() { document.removeEventListener('keydown', this.onKey) },
  methods: {
    onCancel()  { if (!this.loading) this.$emit('cancel') },
    onConfirm() { if (!this.loading) this.$emit('confirm') },
    onKey(e) {
      if (this.loading) return
      if (e.key === 'Escape') this.onCancel()
      else if (e.key === 'Enter') this.onConfirm()
    },
  },
}
</script>

<style scoped>
.cm-overlay {
  position: fixed; inset: 0;
  background: rgba(15, 23, 42, .45);
  backdrop-filter: blur(4px);
  z-index: 500;
  display: flex; align-items: center; justify-content: center;
  padding: 20px;
}
.cm-box {
  background: var(--bg2);
  border: 1px solid var(--border);
  border-radius: 14px;
  width: 400px; max-width: 100%;
  padding: 26px 26px 22px;
  box-shadow: 0 20px 50px rgba(15,23,42,.18);
  text-align: center;
}
.cm-icon {
  width: 48px; height: 48px;
  border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center;
  margin-bottom: 14px;
}
.cmi-danger  { background: var(--red-dim);     color: var(--red) }
.cmi-warn    { background: var(--yellow-dim);  color: var(--yellow) }
.cmi-default { background: var(--primary-dim); color: var(--primary) }

.cm-title {
  font-size: 16px; font-weight: 800;
  color: var(--text); letter-spacing: -.02em;
  margin-bottom: 8px; line-height: 1.4;
}
.cm-desc {
  font-size: 13.5px; color: var(--text-sub);
  line-height: 1.6; font-weight: 500;
  margin-bottom: 22px; word-break: keep-all;
}

.cm-actions {
  display: flex; gap: 8px;
  justify-content: center;
}
.cm-btn {
  flex: 1;
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 11px 18px; border-radius: 10px;
  font-size: 14px; font-weight: 700;
  cursor: pointer; border: none;
  font-family: inherit; letter-spacing: -.01em;
  transition: all .15s;
}
.cm-btn:disabled { opacity: .55; cursor: not-allowed }

.cm-ghost {
  background: var(--bg3);
  color: var(--text-sub);
}
.cm-ghost:not(:disabled):hover { background: var(--bg4); color: var(--text) }

.cm-primary { background: var(--primary); color: #fff }
.cm-primary:not(:disabled):hover { background: var(--primary-hover) }

.cm-warn { background: var(--yellow); color: #fff }
.cm-warn:not(:disabled):hover { opacity: .9 }

.cm-danger { background: var(--red); color: #fff }
.cm-danger:not(:disabled):hover { opacity: .9 }

.cm-spin {
  width: 13px; height: 13px;
  border: 2px solid rgba(255,255,255,.4);
  border-top-color: #fff;
  border-radius: 50%;
  animation: cmspin .7s linear infinite;
  display: inline-block;
}
@keyframes cmspin { to { transform: rotate(360deg) } }

/* 전환 애니메이션 */
.cm-fade-enter-active, .cm-fade-leave-active { transition: opacity .18s ease }
.cm-fade-enter-from, .cm-fade-leave-to      { opacity: 0 }
.cm-fade-enter-active .cm-box,
.cm-fade-leave-active .cm-box { transition: transform .18s ease }
.cm-fade-enter-from .cm-box,
.cm-fade-leave-to .cm-box     { transform: translateY(10px) }
</style>
