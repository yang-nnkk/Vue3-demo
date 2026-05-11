<template>
  <div>
    <PageHeader title="历史预测记录" description="查看所有已执行的预测任务及其结果" />

    <!-- 过滤卡片 -->
    <BaseCard class="mb-6">
      <div class="flex flex-wrap items-end gap-4">
        <!-- 状态过滤 -->
        <div class="min-w-[140px]">
          <div class="relative">
            <select
              v-model="filter.status"
              class="w-full appearance-none px-3 py-2 text-sm border border-border rounded bg-white text-text-primary focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base pr-8 cursor-pointer"
            >
              <option value="">全部</option>
              <option value="1">已完成</option>
              <option value="0">进行中</option>
              <option value="2">失败</option>
            </select>
            <SvgIcon name="chevronDown" :size="14" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-text-secondary pointer-events-none" />
          </div>
        </div>

        <!-- Type Filter -->
        <div class="min-w-[140px]">
          <div class="relative">
            <select
              v-model="filter.prediction_type"
              class="w-full appearance-none px-3 py-2 text-sm border border-border rounded bg-white text-text-primary focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base pr-8 cursor-pointer"
            >
              <option value="">全部</option>
              <option value="single">单次预测</option>
              <option value="merge">合并预测</option>
            </select>
            <SvgIcon name="chevronDown" :size="14" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-text-secondary pointer-events-none" />
          </div>
        </div>

        <!-- Search -->
        <div class="flex-1 min-w-[200px]">
          <div class="relative">
            <SvgIcon name="search" :size="15" class="absolute left-3 top-1/2 -translate-y-1/2 text-text-secondary" />
            <input
              v-model="searchQuery"
              type="text"
              placeholder="搜索任务名称..."
              class="w-full pl-9 pr-3 py-2 text-sm border border-border rounded bg-white focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base"
            />
          </div>
        </div>

        <!-- Date Range Filter -->
        <div class="min-w-[320px]">
          <DateRangePicker
            v-model="dateRange"
            @change="handleDateRangeChange"
          />
        </div>

        <!-- Actions -->
        <BaseButton variant="outline" icon="refresh" @click="loadTasks">
          刷新
        </BaseButton>
      </div>
    </BaseCard>

    <!-- 任务列表 -->
    <BaseCard title="预测任务列表">
      <!-- 批量操作工具栏 -->
      <div class="mb-4 p-3 bg-primary-light/20 border border-primary/20 rounded-lg flex items-center justify-between transition-all duration-200 min-h-[48px]"
           :class="selectedTaskIds.length === 0 ? 'opacity-0 invisible pointer-events-none' : 'opacity-100 visible pointer-events-auto'">
        <div class="flex items-center gap-3">
          <div class="flex items-center gap-2">
            <input
              type="checkbox"
              :checked="selectedTaskIds.length > 0"
              @change="clearSelection"
              class="w-4 h-4 text-primary bg-white border-border rounded focus:ring-primary/50 focus:ring-2 focus:ring-offset-0 cursor-pointer"
            />
            <span class="text-sm font-medium text-text-primary">
              已选择 <span class="text-primary font-bold">{{ selectedTaskIds.length }}</span> 项任务
            </span>
          </div>
        </div>
        <div class="flex items-center gap-2">
          <BaseButton
            variant="danger"
            icon="trash"
            :loading="batchDeleting"
            :disabled="batchDeleting"
            @click="handleBatchDelete"
            size="sm"
          >
            批量删除
          </BaseButton>
        </div>
      </div>

      <BaseTable
        :columns="columns"
        :data="paginatedTasks"
        :selectable="true"
        :selection="selectedTaskIds"
        @selection-change="handleSelectionChange"
      >
        <template #task_name="{ row }">
          <div
            class="cursor-pointer hover:text-primary transition-colors"
            @dblclick="handleRename(row)"
            :title="'双击重命名' + (renamingId === row.id ? ' (重命名中...)' : '')"
          >
            <div class="flex items-center gap-1.5">
              <span :class="renamingId === row.id ? 'opacity-50' : ''">
                {{ row.task_name }}
              </span>
              <SvgIcon
                v-if="renamingId === row.id"
                name="loader"
                :size="12"
                class="animate-spin text-text-secondary"
              />
            </div>
          </div>
        </template>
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
          <div class="flex items-center gap-2">
            <router-link
              v-if="row.status === 1"
              :to="`/home/predict/${row.id}`"
              class="inline-flex items-center gap-1 text-xs text-primary hover:text-primary-dark font-medium transition-base"
            >
              <SvgIcon name="eye" :size="14" />
              查看结果
            </router-link>
            <button
              v-if="row.status === 1"
              :class="[
                'p-1.5 rounded transition-base',
                exportingId === row.id
                  ? 'opacity-50 cursor-not-allowed bg-gray-100'
                  : 'hover:bg-success-light text-text-secondary hover:text-success cursor-pointer'
              ]"
              :title="exportingId === row.id ? '导出中...' : '导出结果'"
              :disabled="exportingId === row.id"
              @click="handleExport(row)"
            >
              <SvgIcon
                name="download"
                :size="14"
                :class="exportingId === row.id ? 'animate-spin' : ''"
              />
            </button>
            <button
              :class="[
                'p-1.5 rounded transition-base',
                deletingId === row.id
                  ? 'opacity-50 cursor-not-allowed bg-gray-100'
                  : 'hover:bg-danger-light text-text-secondary hover:text-danger cursor-pointer'
              ]"
              :title="deletingId === row.id ? '删除中...' : '删除任务'"
              :disabled="deletingId === row.id"
              @click="handleDelete(row)"
            >
              <SvgIcon
                name="trash"
                :size="14"
                :class="deletingId === row.id ? 'animate-spin' : ''"
              />
            </button>
          </div>
        </template>
      </BaseTable>

      <!-- 分页 -->
      <Pagination
        v-if="sortedTasks.length > 0"
        :current-page="currentPage"
        :page-size="pageSize"
        :total-items="sortedTasks.length"
        @page-change="handlePageChange"
        @page-size-change="handlePageSizeChange"
        class="mt-4"
      />
    </BaseCard>

    <!-- Confirmation Dialog -->
    <ConfirmDialog ref="confirmDialogRef" />
    <!-- Rename Dialog -->
    <RenameDialog ref="renameDialogRef" />
    <!-- Export Dialog -->
    <ExportDialog ref="exportDialogRef" />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch, onUnmounted } from 'vue'
import PageHeader from '@/components/PageHeader.vue'
import BaseCard from '@/components/BaseCard.vue'
import BaseTable from '@/components/BaseTable.vue'
import BaseButton from '@/components/BaseButton.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import SvgIcon from '@/components/SvgIcon.vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import RenameDialog from '@/components/RenameDialog.vue'
import ExportDialog from '@/components/ExportDialog.vue'
import { getPredictionTasks, deleteTask, renameTask, batchDeleteTasks, exportTaskResults } from '@/api/index.js'
import DateRangePicker from '@/components/DateRangePicker.vue'
import Pagination from '@/components/Pagination.vue'

const tasks = ref([])
const searchQuery = ref('')
const filter = reactive({
  status: '',
  prediction_type: '',
  // 日期范围在dateRange对象中单独管理
})

// 日期范围
const dateRange = ref({
  start: '',
  end: ''
})

// 分页
const currentPage = ref(1)
const pageSize = ref(10)

// 从localStorage恢复筛选状态
try {
  const savedFilter = localStorage.getItem('historyViewFilter')
  if (savedFilter) {
    const parsed = JSON.parse(savedFilter)
    if (parsed.status !== undefined) filter.status = parsed.status
    if (parsed.prediction_type !== undefined) filter.prediction_type = parsed.prediction_type
    if (parsed.dateRange) dateRange.value = parsed.dateRange
  }
} catch (e) {
  console.warn('恢复筛选状态失败:', e)
}


// 保存筛选状态到localStorage
function saveFilterState() {
  try {
    const state = {
      status: filter.status,
      prediction_type: filter.prediction_type,
      dateRange: dateRange.value
    }
    localStorage.setItem('historyViewFilter', JSON.stringify(state))
  } catch (e) {
    console.warn('保存筛选状态失败:', e)
  }
}


const confirmDialogRef = ref(null)
const renameDialogRef = ref(null)
const pollingInterval = ref(null)

// 是否有待处理任务
const hasPendingTasks = computed(() => {
  return tasks.value.some(task => task.status === 0)
})


const columns = [
  { key: 'task_name', label: '任务名称' },
  { key: 'prediction_type', label: '类型', width: 'w-24' },
  { key: 'product_count', label: '商品数', width: 'w-20', align: 'right' },
  { key: 'predict_days', label: '预测天数', width: 'w-24', align: 'right' },
  { key: 'status', label: '状态', width: 'w-24' },
  { key: 'start_time', label: '开始时间' },
  { key: 'end_time', label: '完成时间' },
  { key: 'actions', label: '操作', width: 'w-28', align: 'center' },
]

const filteredTasks = computed(() => {
  let result = tasks.value

  // 按任务名搜索
  if (searchQuery.value) {
    const q = searchQuery.value.toLowerCase()
    result = result.filter(t => t.task_name.toLowerCase().includes(q))
  }

  // 按日期范围筛选
  if (dateRange.value.start) {
    const start = new Date(dateRange.value.start)
    result = result.filter(t => {
      const taskDate = new Date(t.create_time)
      return taskDate >= start
    })
  }

  if (dateRange.value.end) {
    const end = new Date(dateRange.value.end)
    // 结束日期设为当天末尾
    end.setHours(23, 59, 59, 999)
    result = result.filter(t => {
      const taskDate = new Date(t.create_time)
      return taskDate <= end
    })
  }

  return result
})


// 筛选后的任务（排序）
const sortedTasks = computed(() => {
  return filteredTasks.value
})

// 分页截取
const paginatedTasks = computed(() => {
  const startIndex = (currentPage.value - 1) * pageSize.value
  const endIndex = startIndex + pageSize.value
  return sortedTasks.value.slice(startIndex, endIndex)
})

const deletingId = ref(null)
const renamingId = ref(null)
const selectedTaskIds = ref([])
const batchDeleting = ref(false)
const exportDialogRef = ref(null)
const exportingId = ref(null)

async function handleDelete(row) {
  // 弹出确认框
  const confirmed = await confirmDialogRef.value?.open(
    '确认删除',
    `确定要删除任务 "${row.task_name}" 吗？此操作不可撤销。`,
    {
      confirmText: '删除',
      cancelText: '取消',
      confirmVariant: 'danger',
      width: 'sm'
    }
  )

  if (!confirmed) {
    return // 用户取消
  }

  deletingId.value = row.id
  try {
    await deleteTask(row.id)
    // 从列表移除
    tasks.value = tasks.value.filter(t => t.id !== row.id)
  } catch (error) {
    console.error('删除任务失败:', error)
    alert(`删除失败: ${error.message}`)
  } finally {
    deletingId.value = null
  }
}

async function handleRename(row) {
  // 弹出重命名框
  const newName = await renameDialogRef.value?.open(
    '重命名任务',
    `为任务 "${row.task_name}" 输入新名称：`,
    row.task_name,
    {
      confirmText: '保存',
      cancelText: '取消',
      confirmVariant: 'primary',
      width: 'sm',
      placeholder: '请输入任务名称'
    }
  )

  if (!newName || newName.trim() === row.task_name) {
    return // 用户取消或名称未变
  }

  renamingId.value = row.id
  try {
    const updatedTask = await renameTask(row.id, newName)
    // 更新本地任务名
    const taskIndex = tasks.value.findIndex(t => t.id === row.id)
    if (taskIndex !== -1) {
      tasks.value[taskIndex].task_name = updatedTask.task_name
    }
  } catch (error) {
    console.error('重命名任务失败:', error)
    alert(`重命名失败: ${error.message}`)
  } finally {
    renamingId.value = null
  }
}

// 选择变化回调
function handleSelectionChange(newSelection) {
  selectedTaskIds.value = newSelection
}

// 清空选择
function clearSelection() {
  selectedTaskIds.value = []
}

// 批量删除确认
async function handleBatchDelete() {
  if (selectedTaskIds.value.length === 0) {
    return
  }

  // 获取选中任务名用于确认
  const selectedTasks = tasks.value.filter(task => selectedTaskIds.value.includes(task.id))
  const taskNames = selectedTasks.map(task => `"${task.task_name}"`).join('、')

  // 弹出批量删除确认
  const confirmed = await confirmDialogRef.value?.open(
    '确认批量删除',
    `确定要删除以下 ${selectedTaskIds.value.length} 个任务吗？此操作不可撤销。\n\n${taskNames}`,
    {
      confirmText: '批量删除',
      cancelText: '取消',
      confirmVariant: 'danger',
      width: 'md'
    }
  )

  if (!confirmed) {
    return // 用户取消
  }

  batchDeleting.value = true
  try {
    await batchDeleteTasks(selectedTaskIds.value)
    // 从列表移除已删除任务
    tasks.value = tasks.value.filter(t => !selectedTaskIds.value.includes(t.id))
    // 清空选中
    selectedTaskIds.value = []
  } catch (error) {
    console.error('批量删除任务失败:', error)
    alert(`批量删除失败: ${error.message}`)
  } finally {
    batchDeleting.value = false
  }
}

// 导出结果
async function handleExport(row) {
  if (row.status !== 1) {
    alert('只有已完成的任务才能导出结果')
    return
  }

  // 弹出导出选项
  const options = await exportDialogRef.value?.open(
    '导出预测结果',
    `请选择任务 "${row.task_name}" 的导出格式和选项：`,
    {
      width: 'md'
    }
  )

  if (!options) {
    return // 用户取消
  }

  exportingId.value = row.id
  try {
    const result = await exportTaskResults(
      row.id,
      options.format,
      options.grouped
    )
    console.log('导出成功:', result.filename)
  } catch (error) {
    console.error('导出任务结果失败:', error)
    alert(`导出失败: ${error.message}`)
  } finally {
    exportingId.value = null
  }
}



// 日期范围变化
function handleDateRangeChange(range) {
  // v-model已自动同步
  saveFilterState()
}

async function loadTasks() {
  tasks.value = await getPredictionTasks(filter)
}

// 切页
function handlePageChange(newPage) {
  currentPage.value = newPage
}

function handlePageSizeChange(newSize) {
  pageSize.value = newSize
  currentPage.value = 1
}

onMounted(() => {
  loadTasks()
  // 开始轮询待处理任务
  startPolling()
})

onUnmounted(() => {
  stopPolling()
})

// 监听筛选条件变化，重新加载
watch(() => [filter.status, filter.prediction_type], loadTasks)

// 筛选变化时保存到localStorage
watch(() => [filter.status, filter.prediction_type, dateRange.value.start, dateRange.value.end], saveFilterState, { deep: true })

// 筛选条件变化时重置到第一页
watch(() => [filter.status, filter.prediction_type, dateRange.value.start, dateRange.value.end, searchQuery.value], () => {
  currentPage.value = 1
})


// 轮询相关
function startPolling() {
  // 先清掉已有定时器
  stopPolling()

  // 有待处理任务时每5秒轮询一次
  pollingInterval.value = setInterval(() => {
    if (hasPendingTasks.value) {
      loadTasks()
    }
  }, 5000) // 5 seconds
}

function stopPolling() {
  if (pollingInterval.value) {
    clearInterval(pollingInterval.value)
    pollingInterval.value = null
  }
}
</script>
