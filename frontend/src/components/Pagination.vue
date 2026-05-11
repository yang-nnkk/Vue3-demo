<template>
  <div class="pagination">
    <!-- 分页信息 -->
    <div class="flex items-center justify-between">
      <!-- 左侧：分页信息 -->
      <div class="text-sm text-text-secondary">
        显示 {{ startItem }}-{{ endItem }} 条，共 {{ totalItems }} 条
      </div>

      <!-- 中间：页面导航 -->
      <div class="flex items-center gap-1">
        <!-- 每页条数选择 -->
        <div class="mr-4">
          <select
            v-model="internalPageSize"
            class="px-2 py-1 text-sm border border-border rounded bg-white focus:outline-none focus:ring-1 focus:ring-primary/30 focus:border-primary"
            @change="handlePageSizeChange"
          >
            <option v-for="size in pageSizeOptions" :key="size" :value="size">
              每页 {{ size }} 条
            </option>
          </select>
        </div>

        <!-- 上一页 -->
        <BaseButton
          :disabled="currentPage === 1"
          variant="ghost"
          size="sm"
          icon="chevronLeft"
          @click="goToPage(currentPage - 1)"
          class="!px-2"
          title="上一页"
        />

        <!-- 页码 -->
        <div class="flex items-center gap-1">
          <!-- 第一页 -->
          <BaseButton
            v-if="showFirstPage"
            variant="ghost"
            size="sm"
            @click="goToPage(1)"
            :class="['!px-3', currentPage === 1 ? '!bg-primary-light !text-primary' : '']"
          >
            1
          </BaseButton>

          <!-- 前导省略号 -->
          <span v-if="showLeftEllipsis" class="px-2 text-text-tertiary">...</span>

          <!-- 中间页码 -->
          <BaseButton
            v-for="page in visiblePages"
            :key="page"
            variant="ghost"
            size="sm"
            @click="goToPage(page)"
            :class="['!px-3', currentPage === page ? '!bg-primary-light !text-primary' : '']"
          >
            {{ page }}
          </BaseButton>

          <!-- 后导省略号 -->
          <span v-if="showRightEllipsis" class="px-2 text-text-tertiary">...</span>

          <!-- 最后一页 -->
          <BaseButton
            v-if="showLastPage"
            variant="ghost"
            size="sm"
            @click="goToPage(totalPages)"
            :class="['!px-3', currentPage === totalPages ? '!bg-primary-light !text-primary' : '']"
          >
            {{ totalPages }}
          </BaseButton>
        </div>

        <!-- 下一页 -->
        <BaseButton
          :disabled="currentPage === totalPages"
          variant="ghost"
          size="sm"
          icon="chevronRight"
          @click="goToPage(currentPage + 1)"
          class="!px-2"
          title="下一页"
        />

        <!-- 跳转 -->
        <div class="ml-4 flex items-center gap-2">
          <span class="text-sm text-text-secondary">跳转</span>
          <input
            v-model="jumpPage"
            type="number"
            min="1"
            :max="totalPages"
            class="w-16 px-2 py-1 text-sm border border-border rounded bg-white text-text-primary focus:outline-none focus:ring-1 focus:ring-primary/30 focus:border-primary"
            @keyup.enter="handleJump"
          />
          <span class="text-sm text-text-secondary">页</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import BaseButton from './BaseButton.vue'

const props = defineProps({
  // 当前页码（1-based）
  currentPage: {
    type: Number,
    default: 1,
    validator: (value) => value >= 1
  },
  // 每页条数
  pageSize: {
    type: Number,
    default: 10,
    validator: (value) => value > 0
  },
  // 总条数
  totalItems: {
    type: Number,
    default: 0,
    validator: (value) => value >= 0
  },
  // 可见页码数（不包括第一页和最后一页）
  maxVisiblePages: {
    type: Number,
    default: 5
  },
  // 每页条数选项
  pageSizeOptions: {
    type: Array,
    default: () => [10, 25, 50, 100]
  }
})

const emit = defineEmits(['page-change', 'page-size-change'])

// 内部状态
const internalPageSize = ref(props.pageSize)
const jumpPage = ref('')

// 计算总页数
const totalPages = computed(() => {
  return Math.max(1, Math.ceil(props.totalItems / internalPageSize.value))
})

// 计算显示的起始和结束条数
const startItem = computed(() => {
  return props.totalItems === 0 ? 0 : (props.currentPage - 1) * internalPageSize.value + 1
})

const endItem = computed(() => {
  const end = props.currentPage * internalPageSize.value
  return Math.min(end, props.totalItems)
})

// 计算可见页码
const visiblePages = computed(() => {
  const pages = []
  let start = Math.max(2, props.currentPage - Math.floor(props.maxVisiblePages / 2))
  let end = Math.min(totalPages.value - 1, start + props.maxVisiblePages - 1)

  // 调整起始位置以确保显示指定数量的页码
  if (end - start + 1 < props.maxVisiblePages) {
    start = Math.max(2, end - props.maxVisiblePages + 1)
  }

  for (let i = start; i <= end; i++) {
    if (i > 1 && i < totalPages.value) {
      pages.push(i)
    }
  }

  return pages
})

// 是否显示第一页（当不在可见范围内时）
const showFirstPage = computed(() => {
  return totalPages.value > 1 && !visiblePages.value.includes(1)
})

// 是否显示最后一页（当不在可见范围内时）
const showLastPage = computed(() => {
  return totalPages.value > 1 && !visiblePages.value.includes(totalPages.value)
})

// 是否显示左侧省略号
const showLeftEllipsis = computed(() => {
  return showFirstPage.value && visiblePages.value[0] > 2
})

// 是否显示右侧省略号
const showRightEllipsis = computed(() => {
  return showLastPage.value && visiblePages.value[visiblePages.value.length - 1] < totalPages.value - 1
})

// 跳转到指定页面
function goToPage(page) {
  const validPage = Math.max(1, Math.min(page, totalPages.value))
  if (validPage !== props.currentPage) {
    emit('page-change', validPage)
  }
}

// 处理每页条数变化
function handlePageSizeChange() {
  emit('page-size-change', internalPageSize.value)
  // 重置到第一页
  goToPage(1)
}

// 处理跳转输入
function handleJump() {
  const page = parseInt(jumpPage.value)
  if (!isNaN(page) && page >= 1 && page <= totalPages.value) {
    goToPage(page)
  }
  jumpPage.value = ''
}

// 监听外部pageSize变化
watch(() => props.pageSize, (newSize) => {
  if (newSize !== internalPageSize.value) {
    internalPageSize.value = newSize
  }
})

// 监听currentPage变化，更新跳转输入框
watch(() => props.currentPage, (newPage) => {
  if (jumpPage.value && parseInt(jumpPage.value) === newPage) {
    jumpPage.value = ''
  }
})
</script>

<style scoped>
.pagination {
  padding: 1rem 0;
  border-top: 1px solid #e5e7eb;
}

input[type="number"]::-webkit-inner-spin-button,
input[type="number"]::-webkit-outer-spin-button {
  -webkit-appearance: none;
  margin: 0;
}

input[type="number"] {
  -moz-appearance: textfield;
}
</style>