<template>
  <div>
    <PageHeader title="合并预测" description="选择多个已上传的数据文件，合并后统一执行 ARIMA 预测分析" />

    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <!-- Left: File Selection -->
      <div class="lg:col-span-2">
        <BaseCard title="选择数据文件">
          <template #headerExtra>
            <span class="text-xs text-text-secondary">
              已选择 {{ selectedIds.length }} 个文件
            </span>
          </template>

          <!-- Filter Bar -->
          <div class="flex items-center gap-3 mb-4">
            <div class="flex-1 relative">
              <SvgIcon name="search" :size="15" class="absolute left-3 top-1/2 -translate-y-1/2 text-text-secondary" />
              <input
                v-model="searchQuery"
                type="text"
                placeholder="搜索文件名..."
                class="w-full pl-9 pr-3 py-2 text-sm border border-border rounded bg-white focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base"
              />
            </div>
            <div class="relative min-w-[120px]">
              <select
                v-model="filterStatus"
                class="w-full appearance-none px-3 py-2 text-sm border border-border rounded bg-white text-text-primary focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base pr-8 cursor-pointer"
              >
                <option value="">全部状态</option>
                <option value="1">解析成功</option>
                <option value="0">解析失败</option>
              </select>
              <SvgIcon name="chevronDown" :size="14" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-text-secondary pointer-events-none" />
            </div>
            <div class="relative min-w-[100px]">
              <select
                v-model="filterType"
                class="w-full appearance-none px-3 py-2 text-sm border border-border rounded bg-white text-text-primary focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base pr-8 cursor-pointer"
              >
                <option value="">全部类型</option>
                <option value="xlsx">XLSX</option>
                <option value="xls">XLS</option>
                <option value="csv">CSV</option>
              </select>
              <SvgIcon name="chevronDown" :size="14" class="absolute right-2.5 top-1/2 -translate-y-1/2 text-text-secondary pointer-events-none" />
            </div>
            <div class="flex items-center gap-1.5">
              <input
                v-model="dateStart"
                type="date"
                :max="dateEnd || undefined"
                class="w-[140px] px-2 py-2 text-sm border border-border rounded bg-white focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base"
              />
              <span class="text-xs text-text-secondary shrink-0">至</span>
              <input
                v-model="dateEnd"
                type="date"
                :min="dateStart || undefined"
                class="w-[140px] px-2 py-2 text-sm border border-border rounded bg-white focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base"
              />
            </div>
          </div>

          <!-- Select All -->
          <div v-if="filteredFiles.length > 0" class="flex items-center gap-2 mb-3 pb-3 border-b border-border/60">
            <div :class="[
              'w-4.5 h-4.5 rounded border-2 flex items-center justify-center shrink-0 transition-base cursor-pointer',
              isAllFilteredSelected
                ? 'bg-primary border-primary'
                : isSomeFilteredSelected
                  ? 'bg-primary/50 border-primary'
                  : 'border-gray-300 bg-white',
            ]" @click="toggleSelectAllFiltered">
              <svg v-if="isAllFilteredSelected || isSomeFilteredSelected" width="10" height="10" viewBox="0 0 24 24" fill="none">
                <path d="M5 13l4 4L19 7" stroke="white" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
            </div>
            <span class="text-xs text-text-secondary cursor-pointer" @click="toggleSelectAllFiltered">
              {{ isAllFilteredSelected ? '取消全选' : '全选当前筛选结果' }}
            </span>
            <span class="text-xs text-text-secondary ml-auto">
              共 {{ filteredFiles.length }} 个文件
            </span>
          </div>

          <div class="space-y-2">
            <div
              v-for="file in filteredFiles"
              :key="file.id"
              :class="[
                'flex items-center gap-3 p-3 rounded-lg border transition-base cursor-pointer',
                selectedIds.includes(file.id)
                  ? 'border-primary bg-primary-light/50'
                  : 'border-border hover:border-gray-300 hover:bg-gray-50',
              ]"
              @click="toggleFile(file.id)"
            >
              <!-- Checkbox -->
              <div :class="[
                'w-4.5 h-4.5 rounded border-2 flex items-center justify-center shrink-0 transition-base',
                selectedIds.includes(file.id)
                  ? 'bg-primary border-primary'
                  : 'border-gray-300 bg-white',
              ]">
                <svg v-if="selectedIds.includes(file.id)" width="10" height="10" viewBox="0 0 24 24" fill="none">
                  <path d="M5 13l4 4L19 7" stroke="white" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
              </div>

              <!-- File Info -->
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-2">
                  <SvgIcon name="file" :size="15" class="text-text-secondary shrink-0" />
                  <span class="text-sm font-medium text-text-primary truncate">{{ file.file_name }}</span>
                  <span class="inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium bg-gray-100 text-text-secondary uppercase shrink-0">
                    {{ file.file_type }}
                  </span>
                </div>
                <div class="flex items-center gap-4 mt-1 text-xs text-text-secondary">
                  <span>{{ file.record_count }} 条记录</span>
                  <span>{{ file.product_count }} 种商品</span>
                  <span>{{ file.upload_time }}</span>
                </div>
              </div>
            </div>

            <!-- Empty -->
            <div v-if="filteredFiles.length === 0" class="py-8 text-center text-sm text-text-secondary">
              {{ files.length === 0 ? '暂无已上传的文件' : '没有符合筛选条件的文件' }}
            </div>
          </div>
        </BaseCard>
      </div>

      <!-- Right: Config & Action -->
      <div class="space-y-6">
        <!-- Selected Summary -->
        <BaseCard title="合并配置">
          <div class="space-y-4">
            <div>
              <label class="block text-xs font-medium text-text-secondary mb-1.5">已选文件数</label>
              <p class="text-2xl font-bold text-text-primary">{{ selectedIds.length }}</p>
            </div>
            <div>
              <label class="block text-xs font-medium text-text-secondary mb-1.5">预测天数</label>
              <input
                v-model.number="predictDays"
                type="number"
                min="7"
                max="90"
                class="w-full px-3 py-2 text-sm border border-border rounded bg-white focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base"
              />
            </div>
            <div>
              <label class="block text-xs font-medium text-text-secondary mb-1.5">预测商品</label>
              <div v-if="loadingProducts" class="text-xs text-text-secondary py-4 text-center">加载中...</div>
              <div v-else-if="predictProducts.length > 0" class="space-y-2">
                <!-- Available products (left) -->
                <div class="border border-border rounded overflow-hidden">
                  <div class="px-2 py-1.5 bg-gray-50 border-b border-border flex items-center justify-between">
                    <span class="text-xs font-medium text-text-secondary">全部商品（{{ availableProducts.length }}）</span>
                    <button
                      class="text-[10px] text-primary hover:underline cursor-pointer"
                      @click="addAllProducts"
                      :disabled="availableProducts.length === 0"
                      :class="{ 'opacity-40 cursor-not-allowed': availableProducts.length === 0 }"
                    >添加 &gt;&gt;</button>
                  </div>
                  <div class="max-h-28 overflow-y-auto">
                    <div
                      v-for="product in availableProducts"
                      :key="product.id"
                      class="px-2 py-1 text-xs hover:bg-primary-light/20 cursor-pointer flex items-center justify-between border-b border-border last:border-b-0 transition-base"
                      @click="addProduct(product.id)"
                    >
                      <span class="truncate text-text-primary">{{ product.product_name }}</span>
                      <span class="text-[10px] text-text-secondary shrink-0 ml-1">{{ product.category }}</span>
                    </div>
                    <div v-if="availableProducts.length === 0" class="py-3 text-center text-[10px] text-text-secondary">
                      已全部添加
                    </div>
                  </div>
                </div>

                <!-- Selected products (right) -->
                <div class="border border-primary/30 rounded overflow-hidden bg-primary-light/5">
                  <div class="px-2 py-1.5 bg-primary-light/15 border-b border-primary/20 flex items-center justify-between">
                    <span class="text-xs font-medium text-primary">待预测（{{ selectedPredictProductIds.length }}）</span>
                    <button
                      class="text-[10px] text-danger hover:underline cursor-pointer"
                      @click="removeAllProducts"
                      :disabled="selectedPredictProductIds.length === 0"
                      :class="{ 'opacity-40 cursor-not-allowed': selectedPredictProductIds.length === 0 }"
                    >&lt;&lt; 清空</button>
                  </div>
                  <div class="max-h-28 overflow-y-auto">
                    <div
                      v-for="product in selectedProducts"
                      :key="product.id"
                      class="px-2 py-1 text-xs hover:bg-danger-light/20 cursor-pointer flex items-center justify-between border-b border-primary/10 last:border-b-0 transition-base"
                      @click="removeProduct(product.id)"
                    >
                      <span class="truncate text-text-primary">{{ product.product_name }}</span>
                      <span class="text-[10px] text-primary shrink-0 ml-1">{{ product.category }}</span>
                    </div>
                    <div v-if="selectedPredictProductIds.length === 0" class="py-3 text-center text-[10px] text-text-secondary">
                      点击左侧商品添加
                    </div>
                  </div>
                </div>
              </div>
              <div v-else class="text-xs text-text-secondary py-4 text-center border border-border rounded-lg">请选择文件</div>
            </div>
            <div>
              <label class="block text-xs font-medium text-text-secondary mb-1.5">预测算法</label>
              <p class="text-sm text-text-primary font-medium">ARIMA（自动寻优参数）</p>
            </div>
          </div>
        </BaseCard>

        <!-- Selected Files List -->
        <BaseCard title="已选文件">
          <div v-if="selectedFiles.length" class="space-y-2">
            <div
              v-for="f in selectedFiles"
              :key="f.id"
              class="flex items-center justify-between p-2 rounded bg-gray-50 text-sm"
            >
              <span class="truncate text-text-primary">{{ f.file_name }}</span>
              <button
                class="p-1 rounded hover:bg-gray-200 text-text-secondary hover:text-danger transition-base cursor-pointer shrink-0"
                @click="toggleFile(f.id)"
              >
                <SvgIcon name="close" :size="12" />
              </button>
            </div>
          </div>
          <div v-else class="py-4 text-center text-xs text-text-secondary">
            请从左侧选择文件
          </div>
        </BaseCard>

        <!-- Action Button -->
        <BaseButton
          class="w-full"
          size="lg"
          icon="sparkles"
          :disabled="selectedIds.length < 2"
          :loading="submitting"
          @click="handleMerge"
        >
          开始合并预测
        </BaseButton>
        <p v-if="selectedIds.length < 2" class="text-xs text-text-secondary text-center -mt-3">
          请至少选择 2 个文件
        </p>
      </div>
    </div>

    <!-- Success Modal -->
    <BaseModal v-model="showSuccess" title="合并预测完成" width="sm">
      <div class="flex flex-col items-center py-4">
        <div class="w-12 h-12 bg-secondary-light rounded-full flex items-center justify-center mb-3">
          <SvgIcon name="check" :size="24" class="text-secondary" />
        </div>
        <p class="text-sm text-text-primary font-medium mb-1">预测任务已完成</p>
        <p class="text-xs text-text-secondary">合并了 {{ selectedIds.length }} 个文件的数据并执行预测分析</p>
      </div>
      <template #footer>
        <BaseButton variant="outline" @click="showSuccess = false">关闭</BaseButton>
        <BaseButton @click="goToResult">查看结果</BaseButton>
      </template>
    </BaseModal>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import PageHeader from '@/components/PageHeader.vue'
import BaseCard from '@/components/BaseCard.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseModal from '@/components/BaseModal.vue'
import SvgIcon from '@/components/SvgIcon.vue'
import { getUploadFiles, createMergePrediction, getProductsByFile } from '@/api/index.js'

const router = useRouter()
const files = ref([])
const selectedIds = ref([])
const predictDays = ref(30)
const submitting = ref(false)
const showSuccess = ref(false)
const newTaskId = ref(null)

// Product selection
const predictProducts = ref([])
const selectedPredictProductIds = ref([])
const loadingProducts = ref(false)

// Dual-panel computed
const availableProducts = computed(() =>
  predictProducts.value.filter(p => !selectedPredictProductIds.value.includes(p.id))
)
const selectedProducts = computed(() =>
  predictProducts.value.filter(p => selectedPredictProductIds.value.includes(p.id))
)

// Filters
const searchQuery = ref('')
const filterStatus = ref('')
const filterType = ref('')
const dateStart = ref('')
const dateEnd = ref('')

const filteredFiles = computed(() => {
  let result = files.value
  if (searchQuery.value) {
    const q = searchQuery.value.toLowerCase()
    result = result.filter(f => f.file_name.toLowerCase().includes(q))
  }
  if (filterStatus.value !== '') {
    result = result.filter(f => f.status === Number(filterStatus.value))
  }
  if (filterType.value) {
    result = result.filter(f => f.file_type === filterType.value)
  }
  if (dateStart.value) {
    const start = new Date(dateStart.value)
    result = result.filter(f => new Date(f.upload_time) >= start)
  }
  if (dateEnd.value) {
    const end = new Date(dateEnd.value)
    end.setHours(23, 59, 59, 999)
    result = result.filter(f => new Date(f.upload_time) <= end)
  }
  return result
})

const selectedFiles = computed(() =>
  files.value.filter(f => selectedIds.value.includes(f.id))
)

const isAllFilteredSelected = computed(() =>
  filteredFiles.value.length > 0 && filteredFiles.value.every(f => selectedIds.value.includes(f.id))
)

const isSomeFilteredSelected = computed(() =>
  !isAllFilteredSelected.value && filteredFiles.value.some(f => selectedIds.value.includes(f.id))
)

function toggleSelectAllFiltered() {
  if (isAllFilteredSelected.value) {
    // Deselect all filtered files
    const filteredIds = new Set(filteredFiles.value.map(f => f.id))
    selectedIds.value = selectedIds.value.filter(id => !filteredIds.has(id))
  } else {
    // Select all filtered files
    const filteredIds = filteredFiles.value.map(f => f.id)
    const newIds = filteredIds.filter(id => !selectedIds.value.includes(id))
    selectedIds.value = [...selectedIds.value, ...newIds]
  }
}

function toggleFile(id) {
  const idx = selectedIds.value.indexOf(id)
  if (idx > -1) {
    selectedIds.value.splice(idx, 1)
  } else {
    selectedIds.value.push(id)
  }
}

// Load products when selected files change
watch(selectedIds, async (newIds) => {
  if (newIds.length === 0) {
    predictProducts.value = []
    selectedPredictProductIds.value = []
    return
  }
  loadingProducts.value = true
  try {
    const allProducts = []
    const seenIds = new Set()
    for (const fileId of newIds) {
      const products = await getProductsByFile(fileId)
      for (const p of products) {
        if (!seenIds.has(p.id)) {
          seenIds.add(p.id)
          allProducts.push(p)
        }
      }
    }
    predictProducts.value = allProducts
    // Auto-select beverages if any
    const beverages = allProducts.filter(p => p.category === '饮料')
    if (beverages.length > 0) {
      selectedPredictProductIds.value = beverages.map(p => p.id)
    } else {
      selectedPredictProductIds.value = []
    }
  } catch {
    predictProducts.value = []
    selectedPredictProductIds.value = []
  } finally {
    loadingProducts.value = false
  }
}, { deep: true })

// Dual-panel operations
function addProduct(productId) {
  if (!selectedPredictProductIds.value.includes(productId)) {
    selectedPredictProductIds.value.push(productId)
  }
}

function removeProduct(productId) {
  const idx = selectedPredictProductIds.value.indexOf(productId)
  if (idx >= 0) {
    selectedPredictProductIds.value.splice(idx, 1)
  }
}

function addAllProducts() {
  for (const p of availableProducts.value) {
    if (!selectedPredictProductIds.value.includes(p.id)) {
      selectedPredictProductIds.value.push(p.id)
    }
  }
}

function removeAllProducts() {
  selectedPredictProductIds.value = []
}

async function handleMerge() {
  submitting.value = true
  const productIds = selectedPredictProductIds.value.length > 0 ? selectedPredictProductIds.value : null
  const task = await createMergePrediction(selectedIds.value, predictDays.value, productIds)
  newTaskId.value = task.id
  submitting.value = false
  showSuccess.value = true
}

function goToResult() {
  showSuccess.value = false
  router.push(`/home/predict/${newTaskId.value}`)
}

onMounted(async () => {
  files.value = await getUploadFiles()
})
</script>
