<template>
  <div v-if="modelValue" class="overlay" @click.self="closeIfIdle">
    <div class="modal">
      <!-- 저장/삭제 중 오버레이 -->
      <div v-if="isSaving || isDeleting" class="busy-overlay">
        <div class="busy-spinner"></div>
        <div class="busy-text">{{ isDeleting ? '삭제 중...' : '저장 중...' }}</div>
      </div>

      <div class="modal-title">{{ editProject ? '프로젝트 수정' : '새 프로젝트 등록' }}</div>

      <div class="field">
        <label>
          프로젝트명 *
          <span class="char-count" :class="form.name.length > 35 ? 'over' : ''">{{ form.name.length }}/35</span>
        </label>
        <input v-model="form.name" placeholder="예: Tray QR Reading Machine" :maxlength="35"
               :class="{error: errors.name}" :disabled="isSaving || isDeleting" />
        <span v-if="errors.name" class="err-msg">{{ errors.name }}</span>
      </div>

      <div class="field">
        <label>설명 *</label>
        <input v-model="form.description" placeholder="프로젝트 간단 설명"
               :class="{error: errors.description}" :disabled="isSaving || isDeleting" />
        <span v-if="errors.description" class="err-msg">{{ errors.description }}</span>
      </div>

      <div class="row2">
        <div class="field">
          <label>등록자</label>
          <input :value="form.pm || '-'" readonly class="readonly" title="등록한 사람은 자동으로 기록돼요" />
        </div>
        <div class="field">
          <label>마감일 *</label>
          <input type="date" v-model="form.endDate"
                 :class="{error: errors.endDate}" :disabled="isSaving || isDeleting" />
          <span v-if="errors.endDate" class="err-msg">{{ errors.endDate }}</span>
        </div>
      </div>

      <div class="modal-actions">
        <button v-if="editProject && canRemove" class="btn btn-danger" @click="askRemove = true"
                :disabled="isSaving || isDeleting">
          삭제
        </button>
        <div style="flex:1"></div>
        <button class="btn btn-ghost" @click="close" :disabled="isSaving || isDeleting">
          취소
        </button>
        <button class="btn btn-primary" @click="submit" :disabled="isSaving || isDeleting">
          <span v-if="isSaving" class="btn-spinner"></span>
          <span>{{ isSaving ? '저장 중...' : (editProject ? '저장' : '등록') }}</span>
        </button>
      </div>
    </div>

    <confirm-modal :open="askRemove" title="프로젝트 삭제"
      description="이 프로젝트와 안에 있는 업무가 모두 삭제됩니다." confirm-text="삭제" variant="danger"
      :loading="isDeleting" @confirm="remove" @cancel="askRemove = false" />
  </div>
</template>

<script>
import { auth, canDelete } from '../auth.js'
import ConfirmModal from './ConfirmModal.vue'
export default {
  name: 'ProjectForm',
  components: { ConfirmModal },
  props: { modelValue: Boolean, editProject: Object },
  emits: ['update:modelValue', 'save', 'delete'],
  computed: { canRemove() { return canDelete(this.editProject) } },
  data() {
    return {
      form: { name: '', description: '', pm: (auth.user && auth.user.name) || '', endDate: '' },
      errors: {},
      isSaving: false,
      isDeleting: false,
      askRemove: false,
    }
  },
  watch: {
    editProject(val) {
      this.form = val ? { ...val } : { name: '', description: '', pm: (auth.user && auth.user.name) || '', endDate: '' }
      this.errors = {}
    },
    modelValue(v) {
      // 모달 닫힐 때 저장 중 상태 해제
      if (!v) {
        this.isSaving = false
        this.isDeleting = false; this.askRemove = false
      }
      // 새 등록 모달 열릴 때 폼 초기화
      if (v && !this.editProject) {
        this.form = { name: '', description: '', pm: (auth.user && auth.user.name) || '', endDate: '' }
        this.errors = {}
      }
    }
  },
  methods: {
    close() {
      if (this.isSaving || this.isDeleting) return
      this.$emit('update:modelValue', false)
    },
    closeIfIdle() {
      if (this.isSaving || this.isDeleting) return
      this.close()
    },
    validate() {
      const e = {}
      if (!this.form.name.trim())        e.name = '프로젝트명을 입력하세요'
      if (this.form.name.length > 35)    e.name = '35자 이내로 입력하세요'
      if (!this.form.description.trim()) e.description = '설명을 입력하세요'
      if (!this.form.endDate)            e.endDate = '마감일을 선택하세요'
      this.errors = e
      return Object.keys(e).length === 0
    },
    submit() {
      if (!this.validate()) return
      if (this.isSaving) return
      this.isSaving = true
      // 저장 완료되면 부모가 modelValue=false 로 바꿔주면서 watch 로 자동 해제됨
      this.$emit('save', { ...this.form, id: this.editProject?.id })
      // 안전장치: 10초 지나도 응답 없으면 로딩 해제
      setTimeout(() => { this.isSaving = false }, 10000)
    },
    remove() {
      if (this.isDeleting) return
      this.isDeleting = true
      this.$emit('delete', this.editProject.id)
      setTimeout(() => { this.isDeleting = false }, 10000)
    }
  }
}
</script>

<style scoped>
.overlay {
  position: fixed; inset: 0;
  background: rgba(15, 23, 42, .45);
  backdrop-filter: blur(4px);
  z-index: 300;
  display: flex; align-items: center; justify-content: center;
  animation: fadeIn .15s ease;
}
@keyframes fadeIn { from { opacity: 0 } to { opacity: 1 } }

.modal {
  background: var(--bg2);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 26px 28px;
  width: 480px; max-width: 90vw;
  position: relative;
  box-shadow: var(--shadow-lg);
  animation: slideUp .2s ease;
}
@keyframes slideUp { from { opacity: 0; transform: translateY(8px) } to { opacity: 1; transform: translateY(0) } }

.modal-title {
  font-size: 17px; font-weight: 800;
  color: var(--text); letter-spacing: -.02em;
  margin-bottom: 22px;
}

.field { margin-bottom: 14px }
.field label {
  display: flex; align-items: center; justify-content: space-between;
  font-size: 12px; color: var(--text-sub); font-weight: 600;
  margin-bottom: 6px; letter-spacing: -.01em;
}
.char-count { font-size: 11px; color: var(--muted); font-weight: 500 }
.char-count.over { color: var(--red) }

.field input {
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
.field input:focus { border-color: var(--primary); background: var(--bg2) }
.field input.error { border-color: var(--red) }
.field input:disabled { opacity: .5; cursor: not-allowed }
.field input.readonly { color: var(--text-sub); cursor: default }
.field input.readonly:focus { border-color: var(--border2); background: var(--bg3) }
.err-msg { font-size: 11px; color: var(--red); margin-top: 4px; display: block; font-weight: 500 }

.row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px }

.modal-actions {
  display: flex; align-items: center; gap: 8px;
  margin-top: 22px;
}

.btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 10px 16px; border-radius: 9px;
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

/* 저장 중 스피너 */
.btn-spinner {
  width: 13px; height: 13px;
  border: 2px solid rgba(255,255,255,.4);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin .7s linear infinite;
  display: inline-block;
}
@keyframes spin { to { transform: rotate(360deg) } }

/* 전체 모달을 덮는 busy overlay */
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
</style>
