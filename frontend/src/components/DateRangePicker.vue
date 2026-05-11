<template>
  <div class="date-range-picker">
    <!-- 快捷日期范围选择 -->
    <div class="flex flex-wrap gap-2 mb-3">
      <BaseButton
        v-for="option in quickOptions"
        :key="option.label"
        :variant="isActiveQuickOption(option.value) ? 'primary' : 'outline'"
        size="sm"
        @click="selectQuickOption(option.value)"
      >
        {{ option.label }}
      </BaseButton>
    </div>

    <!-- 自定义日期范围 -->
    <div class="flex items-center gap-3">
      <div class="flex-1 flex items-center">
        <input
          v-model="internalStartDate"
          type="date"
          :max="internalEndDate || today"
          class="w-full px-3 py-2 text-sm border border-border rounded bg-white text-text-primary focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base h-9"
          @change="handleCustomDateChange"
        />
      </div>

      <div class="flex items-center h-9">
        <SvgIcon name="arrowRight" :size="16" class="text-text-tertiary" />
      </div>

      <div class="flex-1 flex items-center h-9">
        <input
          v-model="internalEndDate"
          type="date"
          :min="internalStartDate"
          :max="today"
          class="w-full px-3 py-2 text-sm border border-border rounded bg-white text-text-primary focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base h-9"
          @change="handleCustomDateChange"
        />
      </div>

      <!-- 清除按钮 -->
      <div class="flex items-center h-9">
        <BaseButton
          v-if="internalStartDate || internalEndDate"
          variant="ghost"
          size="sm"
          icon="close"
          @click="clearDates"
          class="text-text-secondary hover:text-text-primary"
          title="清除日期范围"
        />
      </div>
    </div>

    <!-- 错误提示 -->
    <div v-if="errorMessage" class="mt-2 text-xs text-error">
      {{ errorMessage }}
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import BaseButton from './BaseButton.vue'
import SvgIcon from './SvgIcon.vue'

const props = defineProps({
  modelValue: {
    type: Object,
    default: () => ({ start: '', end: '' })
  },
  // 是否允许选未来日期
  allowFuture: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'change'])

const today = new Date().toISOString().split('T')[0]

// 快捷选项
const quickOptions = [
  { label: '今天', value: 'today' },
  { label: '本月', value: 'thisMonth' },
  { label: '上月', value: 'lastMonth' },
  { label: '最近7天', value: 'last7Days' },
  { label: '最近30天', value: 'last30Days' }
]

// 内部日期状态
const internalStartDate = ref(props.modelValue.start || '')
const internalEndDate = ref(props.modelValue.end || '')
const errorMessage = ref('')
const activeQuickOption = ref('')

// 显示的日期范围文本
const displayRange = computed(() => {
  if (!internalStartDate.value && !internalEndDate.value) return ''
  if (internalStartDate.value === internalEndDate.value) {
    return formatDate(internalStartDate.value)
  }
  return `${formatDate(internalStartDate.value)} 至 ${formatDate(internalEndDate.value)}`
})

// 格式化日期为中文格式
function formatDate(dateStr) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' })
}

// 根据快捷选项算日期范围
function getDateRange(option) {
  const today = new Date()
  const result = { start: '', end: '' }

  switch (option) {
    case 'today':
      result.start = result.end = today.toISOString().split('T')[0]
      break
    case 'thisMonth':
      const firstDay = new Date(today.getFullYear(), today.getMonth(), 1)
      result.start = firstDay.toISOString().split('T')[0]
      result.end = today.toISOString().split('T')[0]
      break
    case 'lastMonth':
      const lastMonthFirstDay = new Date(today.getFullYear(), today.getMonth() - 1, 1)
      const lastMonthLastDay = new Date(today.getFullYear(), today.getMonth(), 0)
      result.start = lastMonthFirstDay.toISOString().split('T')[0]
      result.end = lastMonthLastDay.toISOString().split('T')[0]
      break
    case 'last7Days':
      const last7Days = new Date(today)
      last7Days.setDate(today.getDate() - 6)
      result.start = last7Days.toISOString().split('T')[0]
      result.end = today.toISOString().split('T')[0]
      break
    case 'last30Days':
      const last30Days = new Date(today)
      last30Days.setDate(today.getDate() - 29)
      result.start = last30Days.toISOString().split('T')[0]
      result.end = today.toISOString().split('T')[0]
      break
  }

  return result
}

// 选择快捷日期
function selectQuickOption(option) {
  activeQuickOption.value = option
  const range = getDateRange(option)
  internalStartDate.value = range.start
  internalEndDate.value = range.end
  errorMessage.value = ''
  emitUpdate()
}

// 判断快捷选项是否激活
function isActiveQuickOption(option) {
  if (!activeQuickOption.value) return false
  const range = getDateRange(option)
  return internalStartDate.value === range.start && internalEndDate.value === range.end
}

// 手动选择日期
function handleCustomDateChange() {
  // 校验日期范围
  if (internalStartDate.value && internalEndDate.value) {
    const start = new Date(internalStartDate.value)
    const end = new Date(internalEndDate.value)

    if (start > end) {
      errorMessage.value = '开始日期不能晚于结束日期'
      return
    }
  }

  errorMessage.value = ''
  activeQuickOption.value = ''
  emitUpdate()
}

// 清空日期
function clearDates() {
  internalStartDate.value = ''
  internalEndDate.value = ''
  activeQuickOption.value = ''
  errorMessage.value = ''
  emitUpdate()
}

// 发出更新事件
function emitUpdate() {
  const value = {
    start: internalStartDate.value,
    end: internalEndDate.value
  }
  emit('update:modelValue', value)
  emit('change', value)
}

// 同步外部传入的日期值
watch(() => props.modelValue, (newVal) => {
  if (newVal.start !== internalStartDate.value || newVal.end !== internalEndDate.value) {
    internalStartDate.value = newVal.start || ''
    internalEndDate.value = newVal.end || ''
    activeQuickOption.value = ''
    errorMessage.value = ''
  }
}, { deep: true })
</script>

<style scoped>
.date-range-picker {
  min-width: 280px;
}
</style>