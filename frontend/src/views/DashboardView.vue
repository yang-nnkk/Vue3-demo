<template>
    <div class="dash-board-container">
        <transition name="page" mode="out-in">
  <div>
    <div class="flex items-center justify-between">
      <PageHeader title="系统概览" description="超市饮料销售预测系统数据总览" />
      <BaseButton variant="outline" icon="refresh" size="sm" @click="loadData">
        刷新
      </BaseButton>
    </div>

    <!-- 统计卡片 -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
      <div
        v-for="stat in statCards"
        :key="stat.key"
        class="bg-surface rounded-lg border border-border shadow-card p-5 flex items-center gap-4 hover:shadow-card-hover transition-base min-w-0"
      >
        <div :class="['p-2.5 rounded-lg shrink-0', stat.iconBg]">
          <SvgIcon :name="stat.icon" :size="22" :class="stat.iconColor" />
        </div>
        <div class="min-w-0">
          <p class="text-2xl font-bold text-text-primary truncate">{{ stats[stat.key] ?? '-' }}</p>
          <p class="text-xs text-text-secondary mt-0.5 truncate">{{ stat.label }}</p>
        </div>
      </div>
    </div>

    <!-- 图表区域 -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
      <!-- 销售趋势 -->
      <BaseCard class="lg:col-span-3" title="各商品销售趋势">
        <template #headerExtra>
          <div class="flex items-center gap-2">
            <!-- 商品选择下拉 -->
            <div class="relative" ref="productDropdownRef">
              <button
                class="px-3 py-1 text-xs rounded-md bg-gray-100 text-text-secondary hover:bg-gray-200 transition-base cursor-pointer flex items-center gap-1"
                @click="showProductDropdown = !showProductDropdown"
              >
                商品选择（{{ selectedProductNames.length }}/{{ allProductNames.length }}）
                <svg class="w-3 h-3 transition-transform" :class="{ 'rotate-180': showProductDropdown }" viewBox="0 0 20 20" fill="currentColor">
                  <path fill-rule="evenodd" d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z" clip-rule="evenodd" />
                </svg>
              </button>
              <div
                v-show="showProductDropdown"
                class="absolute right-0 top-full mt-1 w-56 bg-white border border-border rounded-lg shadow-lg z-50 max-h-64 overflow-y-auto"
              >
                <div class="p-2 border-b border-border flex items-center justify-between sticky top-0 bg-white">
                  <label class="flex items-center gap-2 text-xs cursor-pointer" @click="toggleAllProducts">
                    <input type="checkbox" :checked="isAllSelected" class="w-3.5 h-3.5 rounded" readonly />
                    <span class="font-medium text-text-primary">全选</span>
                  </label>
                  <button class="text-xs text-primary hover:underline cursor-pointer" @click="resetToTop5">重置Top5</button>
                </div>
                <label
                  v-for="name in allProductNames"
                  :key="name"
                  class="flex items-center gap-2 px-3 py-1.5 text-xs hover:bg-gray-50 cursor-pointer"
                >
                  <input
                    type="checkbox"
                    :checked="selectedProductNames.includes(name)"
                    @change="toggleProduct(name)"
                    class="w-3.5 h-3.5 rounded cursor-pointer"
                  />
                  <span class="truncate text-text-primary">{{ name }}</span>
                  <span class="ml-auto text-text-secondary shrink-0">{{ productTotalMap[name] || 0 }}</span>
                </label>
              </div>
            </div>
            <!-- 时间范围 -->
            <button
              v-for="opt in rangeOptions"
              :key="opt.value"
              :class="[
                'px-3 py-1 text-xs rounded-md transition-base cursor-pointer',
                trendRange === opt.value
                  ? 'bg-primary text-white font-medium'
                  : 'bg-gray-100 text-text-secondary hover:bg-gray-200'
              ]"
              @click="changeRange(opt.value)"
            >
              {{ opt.label }}
            </button>
          </div>
        </template>
        <MultiLineChart
          v-if="renderCharts && filteredSeries.length"
          title=""
          :dates="trendData.dates"
          :series="filteredSeries"
          :height="chartHeight"
        />
        <div v-else class="flex items-center justify-center h-[340px] text-text-secondary text-sm">
          {{ trendLoading ? '加载中...' : '暂无数据' }}
        </div>
      </BaseCard>

      <!-- 商品销量占比 -->
      <BaseCard title="商品销量占比" class="lg:col-span-3">
        <PieChart
          v-if="renderCharts && trendData.pieData.length"
          title=""
          :data="trendData.pieData"
          :height="340"
        />
        <div v-else class="flex items-center justify-center h-[340px] text-text-secondary text-sm">
          加载中...
        </div>
      </BaseCard>
    </div>

    <!-- 最近上传数据 -->
    <BaseCard title="最近上传文件" class="mb-6">
      <template #headerExtra>
        <router-link to="/home/upload" class="text-xs text-primary hover:text-primary-dark transition-base font-medium">
          查看全部
        </router-link>
      </template>
      <BaseTable :columns="fileColumns" :data="recentFiles">
        <template #file_type="{ value }">
          <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-text-secondary uppercase">
            {{ value }}
          </span>
        </template>
        <template #file_size="{ value }">
          {{ formatSize(value) }}
        </template>
        <template #status="{ value }">
          <StatusBadge :type="value === 1 ? 'success' : 'error'" :label="value === 1 ? '成功' : '失败'" />
        </template>
      </BaseTable>
    </BaseCard>

    <!-- 最近预测数据 -->
    <BaseCard title="最近预测任务">
      <template #headerExtra>
        <router-link to="/home/history" class="text-xs text-primary hover:text-primary-dark transition-base font-medium">
          查看全部
        </router-link>
      </template>
      <BaseTable :columns="taskColumns" :data="recentTasks">
        <template #prediction_type="{ value }">
          <span :class="[
            'inline-flex items-center px-2 py-0.5 rounded text-xs font-medium',
            value === 'merge' ? 'bg-violet-50 text-violet-600' : 'bg-primary-light text-primary'
          ]">
            {{ value === 'merge' ? '合并预测' : '单次预测' }}
          </span>
        </template>
        <template #status="{ value }">
          <StatusBadge
            :type="value === 1 ? 'success' : value === 0 ? 'info' : 'error'"
            :label="value === 1 ? '已完成' : value === 0 ? '进行中' : '失败'"
          />
        </template>
        <template #actions="{ row }">
          <router-link
            v-if="row.status === 1"
            :to="`/home/predict/${row.id}`"
            class="inline-flex items-center gap-1 text-xs text-primary hover:text-primary-dark font-medium transition-base"
          >
            <SvgIcon name="eye" :size="13" />
            查看结果
          </router-link>
        </template>
      </BaseTable>
    </BaseCard>
  </div>
        </transition>
    </div>

</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import PageHeader from '@/components/PageHeader.vue'
import BaseCard from '@/components/BaseCard.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseTable from '@/components/BaseTable.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import SvgIcon from '@/components/SvgIcon.vue'
import MultiLineChart from '@/components/MultiLineChart.vue'
import PieChart from '@/components/PieChart.vue'
import { getDashboardStats, getUploadFiles, getPredictionTasks, getSalesTrend } from '@/api/index.js'

const stats = ref({})
const recentFiles = ref([])
const recentTasks = ref([])
const trendData = reactive({ dates: [], series: [], pieData: [] })
const renderCharts = ref(false)
const trendRange = ref('365')
const trendLoading = ref(false)

// 商品选择
const showProductDropdown = ref(false)
const productDropdownRef = ref(null)
const selectedProductNames = ref([])

const rangeOptions = [
  { label: '近30天', value: '30' },
  { label: '近90天', value: '90' },
  { label: '近180天', value: '180' },
  { label: '近1年', value: '365' },
  { label: '全部', value: 'all' },
]

// 所有商品名，按总销量降序
const allProductNames = computed(() => {
  return [...trendData.series]
    .sort((a, b) => {
      const sumA = a.data.reduce((s, v) => s + v, 0)
      const sumB = b.data.reduce((s, v) => s + v, 0)
      return sumB - sumA
    })
    .map(s => s.name)
})

// 每个商品的总销量
const productTotalMap = computed(() => {
  const map = {}
  for (const s of trendData.series) {
    map[s.name] = s.data.reduce((sum, v) => sum + v, 0)
  }
  return map
})

// 筛选后的 series（只包含选中的商品）
const filteredSeries = computed(() => {
  return trendData.series.filter(s => selectedProductNames.value.includes(s.name))
})

const isAllSelected = computed(() =>
  selectedProductNames.value.length === allProductNames.value.length
)

function toggleProduct(name) {
  const idx = selectedProductNames.value.indexOf(name)
  if (idx >= 0) {
    selectedProductNames.value.splice(idx, 1)
  } else {
    selectedProductNames.value.push(name)
  }
}

function toggleAllProducts() {
  if (isAllSelected.value) {
    selectedProductNames.value = []
  } else {
    selectedProductNames.value = [...allProductNames.value]
  }
}

function resetToTop5() {
  selectedProductNames.value = allProductNames.value.slice(0, 5)
}

// 点击下拉外部关闭
function handleClickOutside(e) {
  if (productDropdownRef.value && !productDropdownRef.value.contains(e.target)) {
    showProductDropdown.value = false
  }
}

// 根据数据量自适应图表高度
const chartHeight = computed(() => {
  const count = filteredSeries.value.length
  if (count <= 3) return 280
  return 340
})

const statCards = [
  { key: 'totalFiles', label: '上传文件数', icon: 'file', iconBg: 'bg-primary-light', iconColor: 'text-primary' },
  { key: 'totalProducts', label: '商品种类', icon: 'cube', iconBg: 'bg-secondary-light', iconColor: 'text-secondary' },
  { key: 'totalTasks', label: '预测任务', icon: 'chart', iconBg: 'bg-warning-light', iconColor: 'text-warning' },
  { key: 'totalRecords', label: '数据记录数', icon: 'database', iconBg: 'bg-violet-50', iconColor: 'text-violet-500' },
]

const fileColumns = [
  { key: 'file_name', label: '文件名' },
  { key: 'file_type', label: '类型', width: 'w-20' },
  { key: 'file_size', label: '大小', width: 'w-24' },
  { key: 'record_count', label: '记录数', width: 'w-20', align: 'right' },
  { key: 'status', label: '状态', width: 'w-24' },
  { key: 'upload_time', label: '上传时间' },
]

const taskColumns = [
  { key: 'task_name', label: '任务名称' },
  { key: 'prediction_type', label: '类型', width: 'w-24' },
  { key: 'product_count', label: '商品数', width: 'w-20', align: 'right' },
  { key: 'predict_days', label: '预测天数', width: 'w-24', align: 'right' },
  { key: 'status', label: '状态', width: 'w-24' },
  { key: 'create_time', label: '创建时间' },
  { key: 'actions', label: '操作', width: 'w-24', align: 'center' },
]

function formatSize(bytes) {
  if (!bytes) return '-'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(1) + ' MB'
}

async function loadData() {
  const [s, fileData, taskData, trend] = await Promise.all([
    getDashboardStats(),
    getUploadFiles(),
    getPredictionTasks(),
    getSalesTrend(trendRange.value),
  ])
  stats.value = s
  recentFiles.value = fileData.slice(0, 5)
  recentTasks.value = taskData.slice(0, 5)
  trendData.dates = trend.dates
  trendData.series = trend.series
  trendData.pieData = trend.pieData
  // 默认选中 Top 5
  resetToTop5()
}

async function changeRange(value) {
  trendRange.value = value
  trendLoading.value = true
  try {
    const trend = await getSalesTrend(value)
    trendData.dates = trend.dates
    trendData.series = trend.series
    trendData.pieData = trend.pieData
    resetToTop5()
  } finally {
    trendLoading.value = false
  }
}

onMounted(async () => {
  await loadData()

  // 延迟渲染图表，避免动画卡顿
  setTimeout(() => {
    renderCharts.value = true
  }, 500)

  document.addEventListener('click', handleClickOutside)
})

onUnmounted(() => {
  document.removeEventListener('click', handleClickOutside)
})
</script>
<style scoped>
.page-enter-active {
    transition: opacity .3s ease, transform 1.5s ease-out;
}
.page-enter-from {
  opacity: 0;
  transform: rotateX(-90deg) scale(2.5);
}
.page-enter-to {
  opacity: 1;
  transform: rotateX(0) scale(1);
}
</style>
