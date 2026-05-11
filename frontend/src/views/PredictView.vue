<template>
  <div>
    <div class="flex items-center justify-between">
      <PageHeader title="预测结果" description="ARIMA 模型拟合与预测可视化分析" />
      <BaseButton variant="outline" size="sm" @click="$router.back()">
        返回
      </BaseButton>
    </div>

    <!-- Task Info Bar -->
    <div v-if="task" class="bg-surface rounded-lg border border-border shadow-card p-4 mb-6">
      <div class="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
        <div class="flex items-center gap-1.5">
          <SvgIcon name="sparkles" :size="15" class="text-text-secondary" />
          <span class="text-text-secondary">任务：</span>
          <span class="font-medium text-text-primary">{{ task.task_name }}</span>
        </div>
        <div class="flex items-center gap-1.5">
          <span :class="[
            'inline-flex items-center px-2 py-0.5 rounded text-xs font-medium',
            task.prediction_type === 'merge' ? 'bg-violet-50 text-violet-600' : 'bg-primary-light text-primary'
          ]">
            {{ task.prediction_type === 'merge' ? '合并预测' : '单次预测' }}
          </span>
        </div>
        <div class="flex items-center gap-1.5">
          <SvgIcon name="calendar" :size="14" class="text-text-secondary" />
          <span class="text-text-secondary">{{ task.create_time }}</span>
        </div>
        <div class="flex items-center gap-1.5">
          <span class="text-text-secondary">预测天数：</span>
          <span class="font-medium text-text-primary">{{ task.predict_days }}天</span>
        </div>
        <StatusBadge
          :type="task.status === 1 ? 'success' : task.status === 0 ? 'info' : 'error'"
          :label="task.status === 1 ? '已完成' : task.status === 0 ? '进行中' : '失败'"
        />
        <div class="flex items-center gap-1.5">
          <BaseButton
            variant="outline"
            icon="download"
            :loading="exporting"
            :disabled="exporting"
            @click="handleExport"
            size="sm"
          >
            导出结果
          </BaseButton>
        </div>
      </div>
    </div>

    <!-- Product Tabs -->
    <div v-if="productGroups.length" class="flex items-center gap-1 mb-6 border-b border-border">
      <button
        v-for="(group, idx) in productGroups"
        :key="group.product_name"
        :class="[
          'px-4 py-2.5 text-sm font-medium border-b-2 -mb-px transition-base cursor-pointer text-text-white',
          activeTab === idx
            ? 'border-primary text-primary'
            : 'border-transparent text-text-secondary hover:text-text-white hover:border-white/50',
        ]"
        @click="activeTab = idx"
      >
        {{ group.product_name }}
      </button>
    </div>

    <!-- Charts for Active Product -->
    <div v-if="activeGroup" class="space-y-6">
      <!-- Chart 1: Historical Sales -->
      <BaseCard title="历史销售曲线">
        <LineChart
          :title="activeGroup.product_name + ' — 历史销售趋势'"
          :dates="historyDates"
          :values="historyActual"
          series-name="销售数量"
          :height="340"
        />
      </BaseCard>

      <!-- Chart 2: Sales Proportion Pie -->
      <BaseCard title="各商品销售占比">
        <PieChart
          title="销售数量占比分布"
          :data="pieData"
          :height="340"
        />
      </BaseCard>

      <!-- Chart 3: Fitting Comparison -->
      <BaseCard title="历史拟合与预测对比">
        <FitChart
          :title="activeGroup.product_name + ' — 实际 vs 预测拟合'"
          :dates="fitDates"
          :actual-values="fitActual"
          :predicted-values="fitPredicted"
          :lower-bound="fitLower"
          :upper-bound="fitUpper"
          :split-index="splitIndex"
          :height="400"
        />
      </BaseCard>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="flex items-center justify-center py-20">
      <div class="flex items-center gap-3 text-text-secondary">
        <svg class="animate-spin h-5 w-5" viewBox="0 0 24 24" fill="none">
          <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" class="opacity-25" />
          <path d="M4 12a8 8 0 018-8" stroke="currentColor" stroke-width="3" stroke-linecap="round" class="opacity-75" />
        </svg>
        <span class="text-sm">加载预测结果中...</span>
      </div>
    </div>

    <!-- Processing (polling) -->
    <div v-else-if="polling" class="flex flex-col items-center justify-center py-20 gap-4">
      <div class="flex items-center gap-3 text-primary">
        <svg class="animate-spin h-8 w-8" viewBox="0 0 24 24" fill="none">
          <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" class="opacity-25" />
          <path d="M4 12a8 8 0 018-8" stroke="currentColor" stroke-width="3" stroke-linecap="round" class="opacity-75" />
        </svg>
        <span class="text-lg font-medium">模型训练预测中...</span>
      </div>
      <p class="text-sm text-text-secondary">ARIMA 模型正在分析数据并生成预测结果，请稍候</p>
      <p class="text-xs text-text-secondary">页面将自动刷新，无需手动操作</p>
    </div>

    <!-- Export Dialog -->
    <ExportDialog ref="exportDialogRef" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import PageHeader from '@/components/PageHeader.vue'
import BaseCard from '@/components/BaseCard.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import SvgIcon from '@/components/SvgIcon.vue'
import LineChart from '@/components/LineChart.vue'
import PieChart from '@/components/PieChart.vue'
import FitChart from '@/components/FitChart.vue'
import ExportDialog from '@/components/ExportDialog.vue'
import BaseButton from '@/components/BaseButton.vue'
import { getPredictionResult, getTask, exportTaskResults } from '@/api/index.js'

const route = useRoute()
const loading = ref(true)
const task = ref(null)
const productGroups = ref([])
const activeTab = ref(0)
const exportDialogRef = ref(null)
const exporting = ref(false)
const polling = ref(false)
let pollTimer = null

const activeGroup = computed(() => productGroups.value[activeTab.value] || null)

// 历史折线图数据
const historyDates = computed(() => {
  if (!activeGroup.value) return []
  return activeGroup.value.history.map(r => r.date)
})
const historyActual = computed(() => {
  if (!activeGroup.value) return []
  return activeGroup.value.history.map(r => r.actual_value)
})

// 销售占比饼图数据
const pieData = computed(() => {
  return productGroups.value.map(g => ({
    name: g.product_name,
    value: g.history.reduce((sum, r) => sum + (r.actual_value || 0), 0),
  }))
})

// 拟合对比图数据（历史+预测）
const fitDates = computed(() => {
  if (!activeGroup.value) return []
  const h = activeGroup.value.history.map(r => r.date)
  const f = activeGroup.value.forecast.map(r => r.date)
  return [...h, ...f]
})

const splitIndex = computed(() => {
  if (!activeGroup.value) return 0
  return activeGroup.value.history.length
})

const fitActual = computed(() => {
  if (!activeGroup.value) return []
  const h = activeGroup.value.history.map(r => r.actual_value)
  const f = activeGroup.value.forecast.map(() => null)
  return [...h, ...f]
})

const fitPredicted = computed(() => {
  if (!activeGroup.value) return []
  const h = activeGroup.value.history.map(r => r.predicted_value)
  const f = activeGroup.value.forecast.map(r => r.predicted_value)
  return [...h, ...f]
})

const fitLower = computed(() => {
  if (!activeGroup.value) return []
  const h = activeGroup.value.history.map(r => r.lower_bound)
  const f = activeGroup.value.forecast.map(r => r.lower_bound)
  return [...h, ...f]
})

const fitUpper = computed(() => {
  if (!activeGroup.value) return []
  const h = activeGroup.value.history.map(r => r.upper_bound)
  const f = activeGroup.value.forecast.map(r => r.upper_bound)
  return [...h, ...f]
})

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
  polling.value = false
}

async function pollTaskStatus() {
  const taskId = route.params.taskId
  if (!taskId) return

  try {
    const taskInfo = await getTask(taskId)
    task.value = taskInfo

    if (taskInfo.status !== 0) {
      // 任务已完成或失败，停止轮询并加载结果
      stopPolling()
      await loadResults()
    }
  } catch (err) {
    console.error('[PredictView] 轮询失败:', err)
  }
}

async function loadResults() {
  const taskId = route.params.taskId
  try {
    const groups = await getPredictionResult(taskId)
    productGroups.value = groups
    activeTab.value = 0
  } catch (err) {
    console.error('[PredictView] 加载结果失败:', err)
    productGroups.value = []
  }
}

async function loadData() {
  loading.value = true
  stopPolling()
  const taskId = route.params.taskId

  try {
    const taskInfo = await getTask(taskId)
    task.value = taskInfo

    if (taskInfo.status === 0) {
      // 任务仍在进行中，开始轮询
      loading.value = false
      polling.value = true
      pollTimer = setInterval(pollTaskStatus, 3000)
      return
    }

    // 任务已完成，加载结果
    await loadResults()
  } catch (err) {
    console.error('[PredictView] 加载失败:', err)
    task.value = null
    productGroups.value = []
  } finally {
    loading.value = false
  }
}

async function handleExport() {
  if (!task.value) return

  // 计算导出数据概要
  const productCount = productGroups.value.length
  const historyCount = productGroups.value.reduce((sum, g) => sum + g.history.length, 0)
  const forecastCount = productGroups.value.reduce((sum, g) => sum + g.forecast.length, 0)
  const summary = `包含 ${productCount} 个商品，${historyCount} 条历史数据，${forecastCount} 条预测数据`

  // 弹出导出选项
  const options = await exportDialogRef.value?.open(
    '导出预测结果',
    '请选择导出格式和选项：',
    {
      summary,
      width: 'md'
    }
  )

  if (!options) {
    return // 用户取消
  }

  exporting.value = true
  try {
    const result = await exportTaskResults(
      task.value.id,
      options.format,
      options.grouped
    )
    console.log('导出成功:', result.filename)
  } catch (error) {
    console.error('导出失败:', error)
    alert(`导出失败: ${error.message}`)
  } finally {
    exporting.value = false
  }
}

onMounted(loadData)

onUnmounted(() => {
  stopPolling()
})

watch(() => route.params.taskId, () => {
  if (route.params.taskId) loadData()
})
</script>
