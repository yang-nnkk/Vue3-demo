<template>
  <BaseModal
    v-model="isOpen"
    :title="title"
    :width="width"
    :close-on-backdrop="false"
  >
    <!-- Export Options -->
    <div class="py-4">
      <p class="text-sm text-text-secondary mb-4">{{ message }}</p>

      <!-- Format Selection -->
      <div class="mb-4">
        <label class="block text-sm font-medium text-text-primary mb-2">导出格式</label>
        <div class="flex gap-3">
          <label class="flex items-center cursor-pointer">
            <input
              type="radio"
              v-model="exportFormat"
              value="csv"
              class="w-4 h-4 text-primary bg-white border-border rounded focus:ring-primary/50 focus:ring-2 focus:ring-offset-0 cursor-pointer"
            />
            <span class="ml-2 text-sm text-text-primary">CSV</span>
          </label>
          <label class="flex items-center cursor-pointer">
            <input
              type="radio"
              v-model="exportFormat"
              value="excel"
              class="w-4 h-4 text-primary bg-white border-border rounded focus:ring-primary/50 focus:ring-2 focus:ring-offset-0 cursor-pointer"
            />
            <span class="ml-2 text-sm text-text-primary">Excel</span>
          </label>
        </div>
        <p class="mt-1 text-xs text-text-secondary">
          {{ exportFormat === 'csv' ? 'CSV格式兼容性好，适合数据分析' : 'Excel格式支持多sheet，适合多商品分组' }}
        </p>
      </div>

      <!-- Grouping Option -->
      <div class="mb-6">
        <label class="flex items-center cursor-pointer">
          <input
            type="checkbox"
            v-model="grouped"
            class="w-4 h-4 text-primary bg-white border-border rounded focus:ring-primary/50 focus:ring-2 focus:ring-offset-0 cursor-pointer"
          />
          <span class="ml-2 text-sm text-text-primary">按商品分组导出</span>
        </label>
        <p class="mt-1 text-xs text-text-secondary">
          {{ grouped
            ? '每个商品单独导出为一个sheet/section，适合多商品分析'
            : '所有数据合并到一个表格，适合整体分析' }}
        </p>
      </div>

      <!-- Export Summary -->
      <div v-if="summary" class="p-3 bg-gray-50 rounded border border-gray-200">
        <p class="text-xs text-text-primary font-medium mb-1">导出摘要</p>
        <p class="text-xs text-text-secondary">{{ summary }}</p>
      </div>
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
        variant="primary"
        @click="handleConfirm"
        :loading="loading"
        :disabled="loading"
      >
        {{ confirmText }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { ref, computed } from 'vue'
import BaseModal from './BaseModal.vue'
import BaseButton from './BaseButton.vue'

// 对话框状态
const isOpen = ref(false)
const title = ref('')
const message = ref('')
const exportFormat = ref('csv')
const grouped = ref(false)
const summary = ref('')
const resolveRef = ref(null)
const rejectRef = ref(null)
const loading = ref(false)

// 可配置选项
const width = ref('sm')
const confirmText = ref('导出')
const cancelText = ref('取消')
const showCancel = ref(true)

/**
 * 打开导出对话框，返回Promise<{format, grouped}>
 */
function open(dialogTitle, dialogMessage, options = {}) {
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
  exportFormat.value = options.defaultFormat || 'csv'
  grouped.value = options.defaultGrouped || false
  summary.value = options.summary || ''

  // 应用选项
  confirmText.value = options.confirmText || '导出'
  cancelText.value = options.cancelText || '取消'
  width.value = options.width || 'sm'
  showCancel.value = options.showCancel !== false

  // 显示对话框
  isOpen.value = true

  // 返回Promise
  return new Promise((resolve, reject) => {
    resolveRef.value = resolve
    rejectRef.value = reject
  })
}

async function handleConfirm() {
  loading.value = true
  // 模拟异步操作
  setTimeout(() => {
    if (resolveRef.value) {
      resolveRef.value({
        format: exportFormat.value,
        grouped: grouped.value
      })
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

// 暴露open方法
defineExpose({ open })
</script>

<style scoped>
</style>