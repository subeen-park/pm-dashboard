<template>
  <div v-if="modelValue" class="overlay" @click.self="closeIfIdle">
    <div class="modal">
      <!-- 저장/삭제 중 오버레이 -->
      <div v-if="isBusy" class="busy-overlay">
        <div class="busy-spinner"></div>
        <div class="busy-text">{{ isDeleting ? '삭제 중...' : '저장 중...' }}</div>
      </div>

      <div class="modal-title">{{ limited ? '진행률 · 상태 바꾸기' : (editTask ? '업무 수정' : '업무 추가') }}</div>
      <p v-if="limited" class="limited-note">팀원은 내가 담당인 업무의 진행률과 상태만 바꿀 수 있어요.</p>

      <div class="form-grid">
        <div class="field">
          <label>WBS 번호</label>
          <input v-model="form.wbsCode" placeholder="예: 1.1" :disabled="lockAll" />
        </div>
        <div class="field" style="grid-column:span 2">
          <label>업무명 *</label>
          <input v-model="form.task" placeholder="예: Schematic Design" :disabled="lockAll" :class="{error: errors.task}" />
          <span v-if="errors.task" class="err-msg">{{ errors.task }}</span>
        </div>
        <div class="field">
          <label>등급</label>
          <select v-model="form.priority" :disabled="lockAll">
            <option value="">선택</option>
            <option value="특급">특급</option>
            <option value="고급">고급</option>
            <option value="중급">중급</option>
            <option value="하급">하급</option>
          </select>
        </div>

        <div class="field">
          <label>항목 (그룹)</label>
          <input v-model.trim="form.group" list="tf-groups" placeholder="예: 설계, 개발" :disabled="lockAll" />
          <datalist id="tf-groups">
            <option v-for="g in groupOptions" :key="g" :value="g" />
          </datalist>
        </div>
        <div class="field">
          <label>파트</label>
          <input v-model="form.partname" placeholder="예: 기구 / 전장" :disabled="lockAll" />
        </div>
        <div class="field">
          <label>담당자</label>
          <button type="button" class="people-pick" :disabled="lockAll" @click="pickerOpen = !pickerOpen">
            <span v-if="pickedNames.length" class="pp-names">{{ pickedNames.join(', ') }}</span>
            <span v-else class="pp-empty">담당자 선택</span>
            <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>
          </button>
          <div v-if="pickerOpen && !lockAll" class="pp-menu">
            <div class="pp-title">가입한 팀원</div>
            <div v-if="!users.length" class="pp-hint">불러오는 중...</div>
            <label v-for="u in users" :key="u.id" class="pp-item">
              <input type="checkbox" :checked="pickedNames.includes(u.name)" @change="togglePerson(u.name)" />
              <span>{{ u.name }}</span>
            </label>
            <template v-if="outsiders.length">
              <div class="pp-title">가입하지 않은 이름 <small>(엑셀에서 들어옴)</small></div>
              <label v-for="n in outsiders" :key="n" class="pp-item">
                <input type="checkbox" checked @change="togglePerson(n)" />
                <span>{{ n }}</span>
              </label>
            </template>
            <button type="button" class="pp-done" @click="pickerOpen = false">완료</button>
          </div>
        </div>
        <div class="field">
          <label>진행률(%) <span v-if="progressLocked" class="lock-tag" :title="lockMsg">잠김</span></label>
          <input type="number" v-model.number="form.progress" min="0" max="100" :disabled="isBusy || progressLocked" :title="progressLocked ? lockMsg : ''" />
        </div>

        <div class="field">
          <label>시작일</label>
          <input type="date" v-model="form.startDate" :disabled="lockAll" />
        </div>
        <div class="field">
          <label>종료일 *</label>
          <input type="date" v-model="form.endDate" :disabled="lockAll" :class="{error: errors.endDate}" />
          <span v-if="errors.endDate" class="err-msg">{{ errors.endDate }}</span>
        </div>
        <div class="field" style="grid-column:span 2">
          <label>상태 <span v-if="progressLocked" class="lock-tag">잠김</span></label>
          <div class="status-seg">
            <button v-for="o in STATUS_OPTIONS" :key="o" type="button" :class="{ on: curStatus === o }"
                    :disabled="isBusy || progressLocked" @click="pickStatus(o)">{{ o }}</button>
          </div>
          <span v-if="progressLocked" class="lock-note">{{ lockMsg }}</span>
        </div>
        <div class="field" style="grid-column:1/-1">
          <label>메모</label>
          <input v-model="form.note" placeholder="사유 · 메세지 지원 등 (선택)" :disabled="lockAll" />
        </div>
      </div>

      <div class="modal-actions">
        <button v-if="editTask && !limited && canDelete(editTask)" class="btn btn-danger" @click="requestDelete" :disabled="isBusy">삭제</button>
        <div style="flex:1"></div>
        <button class="btn btn-ghost" @click="close" :disabled="isBusy">취소</button>
        <button class="btn btn-primary" @click="submit" :disabled="isBusy">
          <span v-if="isSaving" class="btn-spinner"></span>
          <span>{{ isSaving ? '저장 중...' : '저장' }}</span>
        </button>
      </div>
    </div>

    <!-- 삭제 확인 모달 -->
    <confirm-modal
      :open="confirmDelete"
      title="업무 삭제"
      :description="`<b>${escapeName(form.task)}</b> 업무를 삭제하시겠습니까?`"
      confirm-text="삭제"
      variant="danger"
      :loading="isDeleting"
      @confirm="doDelete"
      @cancel="confirmDelete=false"
    />
  </div>
</template>

<script>
import { today, addDays, GROUPS, STATUS_OPTIONS, chosenStatus, statusPatch } from '../utils.js'
import ConfirmModal from './ConfirmModal.vue'
import { api } from '../api/index.js'
import { splitPeople } from '../wbsKit.js'
import { canDelete, canChangeStatus, PROGRESS_LOCK_MSG } from '../auth.js'

let usersCache = null   // 가입자 목록 (창을 열 때마다 다시 받지 않게)

const def = () => ({
  group: '기획', task: '', assignee: '',
  startDate: today(), endDate: addDays(today(), 14),
  progress: 0, note: '', jira: '',
  wbsCode: '', partname: '', priority: '', statusLabel: '',
})

export default {
  name: 'TaskForm',
  components: { ConfirmModal },
  props: { modelValue: Boolean, editTask: Object, projectId: String, limited: { type: Boolean, default: false },
    preset: { type: Object, default: null },           // 새 업무 기본값 (항목·날짜 등)
    groups: { type: Array, default: () => [] } },      // 이 프로젝트에 이미 있는 항목들
  emits: ['update:modelValue', 'save', 'delete'],
  data() {
    return {
      form: def(),
      errors: {},
      GROUPS, STATUS_OPTIONS,
      isSaving: false,
      isDeleting: false,
      confirmDelete: false,
      users: usersCache || [], pickerOpen: false,
    }
  },
  computed: {
    isBusy() { return this.isSaving || this.isDeleting },
    lockAll() { return this.isBusy || this.limited },
    // 진행률·상태: 업무를 추가한 사람이나 관리자·PM만 (새 업무는 내가 추가하는 거라 가능)
    progressLocked() { return !!this.editTask && !canChangeStatus(this.editTask) },
    lockMsg() { return PROGRESS_LOCK_MSG },
    groupOptions() { return [...new Set([...this.groups, ...GROUPS])] },
    pickedNames() { return splitPeople(this.form.assignee) },
    // 담당자 칸에 있지만 가입하지 않은 이름 (엑셀 업로드 등)
    outsiders() { const names = this.users.map(u => u.name); return this.pickedNames.filter(n => !names.includes(n)) },
    curStatus() { return chosenStatus(this.form) },
  },
  watch: {
    editTask(v) {
      this.form = v ? { ...def(), ...v } : def()
      this.errors = {}
    },
    modelValue(v) {
      if (!v) { this.isSaving = false; this.isDeleting = false; this.confirmDelete = false }
      if (v && !this.editTask) { this.form = { ...def(), ...(this.preset || {}) }; this.errors = {} }
      if (v) { this.pickerOpen = false; this.loadUsers() }
    },
  },
  methods: {
    canDelete,
    async loadUsers() {
      try { usersCache = await api.getUsers(); this.users = usersCache } catch (e) { /* 목록 없이도 저장은 가능 */ }
    },
    togglePerson(name) {
      const cur = this.pickedNames
      this.form.assignee = (cur.includes(name) ? cur.filter(n => n !== name) : [...cur, name]).join(', ')
    },
    pickStatus(o) { Object.assign(this.form, statusPatch(this.form, o)) },
    close() {
      if (this.isBusy) return
      this.$emit('update:modelValue', false)
    },
    closeIfIdle() {
      if (this.isBusy) return
      this.close()
    },
    validate() {
      const e = {}
      if (!this.form.task.trim())  e.task = '업무명을 입력하세요'
      if (!this.form.endDate)      e.endDate = '종료일을 선택하세요'
      this.errors = e
      return Object.keys(e).length === 0
    },
    submit() {
      if (!this.validate()) return
      if (this.isSaving) return
      this.isSaving = true
      this.$emit('save', { ...this.form, id: this.editTask?.id })
      setTimeout(() => { this.isSaving = false }, 10000)
    },
    requestDelete() {
      if (this.isBusy) return
      this.confirmDelete = true
    },
    doDelete() {
      if (this.isDeleting) return
      this.isDeleting = true
      this.$emit('delete', this.editTask.id)
      setTimeout(() => { this.isDeleting = false; this.confirmDelete = false }, 10000)
    },
    escapeName(s) {
      return String(s || '').replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]))
    },
  }
}
</script>

<style scoped>
.limited-note { margin: -6px 0 14px; font-size: 13px; color: var(--text-sub); background: var(--bg3); padding: 9px 12px; border-radius: 8px }
.field { position: relative }
.people-pick {
  width: 100%; display: flex; align-items: center; gap: 6px; padding: 9px 12px; text-align: left;
  border: 1px solid var(--border2); border-radius: 8px; background: var(--bg3); cursor: pointer; font-family: inherit; color: var(--text);
}
.people-pick:disabled { cursor: not-allowed; opacity: .6 }
.pp-names { flex: 1; min-width: 0; font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis }
.pp-empty { flex: 1; font-size: 14px; color: var(--muted) }
.pp-menu {
  position: absolute; top: calc(100% + 4px); left: 0; z-index: 30; width: 240px; max-height: 300px; overflow-y: auto;
  background: var(--bg2); border: 1px solid var(--border2); border-radius: 10px; box-shadow: var(--shadow-lg); padding: 6px;
}
.pp-title { font-size: 12px; font-weight: 700; color: var(--muted); padding: 6px 8px 4px }
.pp-title small { font-weight: 500 }
.pp-hint { font-size: 12.5px; color: var(--muted); padding: 4px 8px }
.pp-item { display: flex; align-items: center; gap: 8px; padding: 7px 8px; border-radius: 7px; cursor: pointer; font-size: 14px; color: var(--text); font-weight: 500 }
.pp-item:hover { background: var(--bg3) }
.pp-item input { width: 16px !important; height: 16px; flex: none; accent-color: var(--primary) }
.pp-done { width: 100%; margin-top: 4px; padding: 8px; border: none; border-radius: 7px; background: var(--primary-dim); color: var(--primary); font-weight: 700; font-size: 13px; cursor: pointer; font-family: inherit }
.status-seg { display: flex; gap: 6px }
.lock-tag { margin-left: 4px; padding: 1px 6px; border-radius: 5px; background: var(--bg4); color: var(--text-sub); font-size: 11px; font-weight: 700 }
.lock-note { display: block; margin-top: 6px; font-size: 12.5px; color: var(--muted) }
.status-seg button {
  flex: 1; padding: 9px 0; border-radius: 8px; border: 1px solid var(--border2); background: var(--bg2);
  font-size: 13.5px; font-weight: 600; color: var(--text-sub); cursor: pointer; font-family: inherit;
}
.status-seg button:hover:not(:disabled) { background: var(--bg3) }
.status-seg button.on { background: var(--primary-dim); border-color: var(--primary); color: var(--primary); font-weight: 800 }

.overlay {
  position: fixed; inset: 0;
  background: rgba(15, 23, 42, .45);
  backdrop-filter: blur(4px);
  z-index: 300;
  display: flex; align-items: center; justify-content: center;
  padding: 20px;
}
.modal {
  background: var(--bg2);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 26px 28px;
  width: 640px; max-width: 95vw;
  position: relative;
  box-shadow: var(--shadow-lg);
}
.modal-title {
  font-size: 17px; font-weight: 800;
  color: var(--text); letter-spacing: -.02em;
  margin-bottom: 22px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px 14px;
}
.field { display: flex; flex-direction: column }
.field label {
  font-size: 12px; color: var(--text-sub);
  margin-bottom: 6px; font-weight: 600;
  letter-spacing: -.01em;
}
.field input,
.field select {
  width: 100%;
  background: var(--bg3);
  border: 1px solid var(--border2);
  border-radius: 9px;
  padding: 10px 13px;
  color: var(--text); font-size: 14px;
  font-family: inherit; outline: none;
  transition: border-color .15s, background .15s;
  font-weight: 500;
}
.field input::placeholder { color: var(--muted) }
.field input:focus,
.field select:focus { border-color: var(--primary); background: var(--bg2) }
.field input.error { border-color: var(--red) }
.field input:disabled,
.field select:disabled { opacity: .5; cursor: not-allowed }
.err-msg { font-size: 11px; color: var(--red); margin-top: 4px; font-weight: 500 }

.modal-actions {
  display: flex; align-items: center; gap: 8px;
  margin-top: 22px;
}
.btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 10px 18px; border-radius: 9px;
  font-size: 14px; cursor: pointer; border: none;
  font-family: inherit; font-weight: 600;
  letter-spacing: -.01em;
  transition: all .15s;
}
.btn:disabled { opacity: .5; cursor: not-allowed }
.btn-primary { background: var(--primary); color: #fff }
.btn-primary:not(:disabled):hover { background: var(--primary-hover) }
.btn-ghost {
  background: var(--bg2); color: var(--text-sub);
  border: 1px solid var(--border2);
}
.btn-ghost:not(:disabled):hover { background: var(--bg3); color: var(--text); border-color: var(--primary) }
.btn-danger {
  background: var(--bg2); color: var(--red);
  border: 1px solid var(--red-dim);
}
.btn-danger:not(:disabled):hover { background: var(--red-dim) }

.btn-spinner {
  width: 13px; height: 13px;
  border: 2px solid rgba(255,255,255,.4);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin .7s linear infinite;
  display: inline-block;
}
@keyframes spin { to { transform: rotate(360deg) } }

.busy-overlay {
  position: absolute; inset: 0;
  background: rgba(255,255,255,.75);
  backdrop-filter: blur(2px);
  z-index: 10;
  display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  gap: 12px;
  border-radius: 14px;
}
:root[data-theme="dark"] .busy-overlay { background: rgba(31,32,38,.8) }
.busy-spinner {
  width: 32px; height: 32px;
  border: 3px solid var(--border2);
  border-top-color: var(--primary);
  border-radius: 50%;
  animation: spin .9s linear infinite;
}
.busy-text {
  font-size: 13px; font-weight: 600;
  color: var(--text); letter-spacing: -.01em;
}

@media (max-width: 600px) {
  .form-grid { grid-template-columns: 1fr 1fr }
  .field[style*="grid-column:span 2"],
  .field[style*="grid-column:span 3"] { grid-column: 1 / -1 !important }
}
</style>
