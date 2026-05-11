<template>
  <BaseModal
    v-model="isOpen"
    :title="title"
    :width="width"
    :close-on-backdrop="false"
  >
    <!-- Message Content -->
    <div class="py-2">
      <p class="text-sm text-text-secondary mb-2">{{ message }}</p>
      <input
        ref="inputRef"
        v-model="newName"
        type="text"
        :placeholder="placeholder"
        class="w-full px-3 py-2 text-sm border border-border rounded focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base"
        @keyup.enter="handleConfirm"
        @keyup.esc="handleCancel"
      />
    </div>

    <!-- Footer Slot -->
    <template #footer>
      <BaseButton
        variant="outline"
        @click="handleCancel"
        :disabled="loading"
      >
        取消
      </BaseButton>
      <BaseButton
        :variant="confirmVariant"
        @click="handleConfirm"
        :loading="loading"
        :disabled="loading || !newName.trim()"
      >
        {{ confirmText }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue'
import BaseModal from './BaseModal.vue'
import BaseButton from './BaseButton.vue'

// 对话框状态
const isOpen = ref(false)
const title = ref('')
const message = ref('')
const newName = ref('')
const placeholder = ref('')
const resolveRef = ref(null)
const rejectRef = ref(null)
const loading = ref(false)
const inputRef = ref(null)

// 可配置选项
const width = ref('sm')
const confirmText = ref('确认')
const cancelText = ref('取消')
const confirmVariant = ref('primary') // 'primary', 'danger', etc.
const showCancel = ref(true)

/**
 * 打开重命名对话框，返回Promise<string|null>
 */
function open(dialogTitle, dialogMessage, currentName = '', options = {}) {
  // 先关闭已打开的对话框
  if (isOpen.value) {
    if (rejectRef.value) {
      rejectRef.value(new Error('Dialog closed by new open call'))
    }
    isOpen.value = false
  }

  // 重置状态
  loading.value = false
  title.value = dialogTitle
  message.value = dialogMessage
  newName.value = currentName || ''
  placeholder.value = options.placeholder || ''

  // 应用选项
  confirmText.value = options.confirmText || '确认'
  cancelText.value = options.cancelText || '取消'
  confirmVariant.value = options.confirmVariant || 'primary'
  width.value = options.width || 'sm'
  showCancel.value = options.showCancel !== false

  // 显示对话框
  isOpen.value = true

  // 聚焦并选中输入框
  nextTick(() => {
    if (inputRef.value) {
      inputRef.value.focus()
      inputRef.value.select()
    }
  })

  // 返回Promise
  return new Promise((resolve, reject) => {
    resolveRef.value = resolve
    rejectRef.value = reject
  })
}

async function handleConfirm() {
  if (!newName.value.trim()) return

  loading.value = true
  // 模拟异步操作
  setTimeout(() => {
    if (resolveRef.value) {
      resolveRef.value(newName.value.trim())
    }
    closeDialog()
  }, 150)
}

function handleCancel() {
  if (resolveRef.value) {
    resolveRef.value(null)
  }
  closeDialog()
}

function closeDialog() {
  isOpen.value = false
  loading.value = false
  // 延迟清空引用，避免竞态条件
  setTimeout(() => {
    resolveRef.value = null
    rejectRef.value = null
  }, 100)
}

// ESC和背景点击由BaseModal处理（closeOnBackdrop=false）

// 暴露open方法
defineExpose({ open })
</script>

<style scoped>
</style>