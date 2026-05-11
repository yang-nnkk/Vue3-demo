<template>
  <div class="overflow-x-auto">
    <table class="w-full text-sm">
      <thead>
        <tr class="border-b border-border">
          <!-- 选择列 -->
          <th
            v-if="selectable"
            :class="[
              'px-4 py-3 text-left text-xs font-semibold text-text-secondary uppercase tracking-wider whitespace-nowrap',
              'w-10 text-center'
            ]"
          >
            <div class="flex items-center justify-center">
              <input
                type="checkbox"
                :checked="isAllSelected"
                :indeterminate="isIndeterminate"
                @change="toggleSelectAll"
                class="w-4 h-4 text-primary bg-white border-border rounded focus:ring-primary/50 focus:ring-2 focus:ring-offset-0 cursor-pointer"
              />
            </div>
          </th>

          <!-- 数据列 -->
          <th
            v-for="col in columns"
            :key="col.key"
            :class="[
              'px-4 py-3 text-left text-xs font-semibold text-text-secondary uppercase tracking-wider whitespace-nowrap',
              col.align === 'center' ? 'text-center' : '',
              col.align === 'right' ? 'text-right' : '',
              col.width ? col.width : '',
              col.sortable ? 'cursor-pointer hover:bg-gray-50 transition-colors' : '',
            ]"
            @click="col.sortable ? handleSort(col.key) : null"
          >
            <div class="flex items-center gap-1">
              <span>{{ col.label }}</span>
              <!-- 单列排序指示器 -->
              <SvgIcon
                v-if="!multiSort && col.sortable && sortBy === col.key"
                :name="sortOrder === 'asc' ? 'chevronUp' : 'chevronDown'"
                :size="12"
                class="transition-transform"
              />

              <!-- 多列排序指示器 -->
              <div v-if="multiSort && col.sortable" class="flex items-center">
                <template v-for="(sortItem, index) in sortConfig" :key="sortItem.key">
                  <div
                    v-if="sortItem.key === col.key"
                    class="flex items-center gap-0.5 ml-1 px-1 py-0.5 rounded bg-primary-light text-primary text-xs font-medium"
                  >
                    <span>{{ index + 1 }}</span>
                    <SvgIcon
                      :name="sortItem.order === 'asc' ? 'chevronUp' : 'chevronDown'"
                      :size="10"
                      class="transition-transform"
                    />
                  </div>
                </template>
              </div>
            </div>
          </th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="(row, idx) in data"
          :key="idx"
          :class="[
            'border-b border-border/60 last:border-0 transition-base',
            selectable && isRowSelected(row) ? 'bg-primary-light/30' : 'hover:bg-primary-light/40'
          ]"
        >
          <!-- 选择列单元格 -->
          <td
            v-if="selectable"
            class="px-4 py-3 text-center whitespace-nowrap"
          >
            <input
              type="checkbox"
              :checked="isRowSelected(row)"
              @change="toggleRowSelection(row)"
              class="w-4 h-4 text-primary bg-white border-border rounded focus:ring-primary/50 focus:ring-2 focus:ring-offset-0 cursor-pointer"
            />
          </td>

          <!-- 数据列单元格 -->
          <td
            v-for="col in columns"
            :key="col.key"
            :class="[
              'px-4 py-3 text-text-primary whitespace-nowrap',
              col.align === 'center' ? 'text-center' : '',
              col.align === 'right' ? 'text-right' : '',
            ]"
          >
            <slot :name="col.key" :row="row" :value="row[col.key]" :index="idx">
              {{ row[col.key] ?? '-' }}
            </slot>
          </td>
        </tr>
        <!-- Empty state -->
        <tr v-if="!data || data.length === 0">
          <td :colspan="columns.length + (selectable ? 1 : 0)" class="px-4 py-12 text-center text-text-secondary">
            <div class="flex flex-col items-center gap-2">
              <SvgIcon name="database" :size="32" class="text-gray-300" />
              <span>{{ emptyText }}</span>
            </div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import SvgIcon from './SvgIcon.vue'

const props = defineProps({
  columns: { type: Array, required: true },
  data: { type: Array, default: () => [] },
  emptyText: { type: String, default: '暂无数据' },
  // 单列排序（向后兼容）
  sortBy: { type: String, default: '' },
  sortOrder: { type: String, default: 'asc', validator: v => ['asc', 'desc'].includes(v) },
  // 多列排序
  multiSort: { type: Boolean, default: false },
  sortConfig: {
    type: Array,
    default: () => [],
    validator: (config) => config.every(item =>
      item && typeof item === 'object' &&
      'key' in item && 'order' in item &&
      ['asc', 'desc'].includes(item.order)
    )
  },
  // 行选择功能
  selectable: { type: Boolean, default: false },
  selection: {
    type: Array,
    default: () => [],
    validator: (selection) => selection.every(id => typeof id === 'number' || typeof id === 'string')
  },
  // 行ID字段名
  rowIdField: { type: String, default: 'id' }
})

const emit = defineEmits(['sort', 'multiSort', 'selection-change'])

// Shift键按下状态
const shiftPressed = ref(false)

// 是否全选
const isAllSelected = computed(() => {
  if (!props.selectable || props.data.length === 0) return false
  return props.data.every(row => props.selection.includes(row[props.rowIdField]))
})

// 是否部分选中
const isIndeterminate = computed(() => {
  if (!props.selectable || props.data.length === 0) return false
  const selectedCount = props.data.filter(row => props.selection.includes(row[props.rowIdField])).length
  return selectedCount > 0 && selectedCount < props.data.length
})

// 判断行是否选中
function isRowSelected(row) {
  return props.selection.includes(row[props.rowIdField])
}

// 切换行选中
function toggleRowSelection(row) {
  const rowId = row[props.rowIdField]
  const newSelection = [...props.selection]

  if (isRowSelected(row)) {
    // 取消选择
    const index = newSelection.indexOf(rowId)
    if (index > -1) {
      newSelection.splice(index, 1)
    }
  } else {
    // 选择
    newSelection.push(rowId)
  }

  emit('selection-change', newSelection)
}

// 切换全选
function toggleSelectAll(event) {
  if (event.target.indeterminate) {
    // 半选状态，清空选择
    emit('selection-change', [])
  } else if (isAllSelected.value) {
    // 已全选，清空
    emit('selection-change', [])
  } else {
    // 未全选，全选所有行
    const allIds = props.data.map(row => row[props.rowIdField])
    emit('selection-change', allIds)
  }
}

// 监听Shift键
function handleKeyDown(e) {
  if (e.key === 'Shift') {
    shiftPressed.value = true
  }
}

function handleKeyUp(e) {
  if (e.key === 'Shift') {
    shiftPressed.value = false
  }
}

// 挂载时绑定键盘事件
onMounted(() => {
  window.addEventListener('keydown', handleKeyDown)
  window.addEventListener('keyup', handleKeyUp)
})

// 卸载时移除键盘事件
onUnmounted(() => {
  window.removeEventListener('keydown', handleKeyDown)
  window.removeEventListener('keyup', handleKeyUp)
})

function handleSort(columnKey) {
  if (props.multiSort) {
    emit('multiSort', {
      columnKey,
      shiftKey: shiftPressed.value,
      currentConfig: props.sortConfig
    })
  } else {
    emit('sort', columnKey)
  }
}
</script>
