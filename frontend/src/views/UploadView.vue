<template>
  <div>
    <PageHeader title="上传数据" description="上传超市饮料历史销售数据文件，支持 Excel 和 CSV 格式" />

    <!-- 上传区域 -->
    <div class="mb-6">
      <FileUploader @file-selected="handleUpload" />
    </div>

    <!-- 上传进度 -->
    <div v-if="uploading" class="mb-4 p-3 bg-primary-light/20 border border-primary/20 rounded-lg flex items-center gap-3">
      <div class="w-5 h-5 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
      <span class="text-sm text-text-primary">正在上传第 {{ uploadProgress.current }}/{{ uploadProgress.total }} 个文件...</span>
    </div>

    <!-- File List -->
    <BaseCard title="已上传文件列表">
      <!-- Batch Operations Toolbar -->
      <div class="mb-4 p-3 bg-primary-light/20 border border-primary/20 rounded-lg flex items-center justify-between transition-all duration-200 min-h-[48px]"
           :class="selectedFileIds.length === 0 ? 'opacity-0 invisible pointer-events-none' : 'opacity-100 visible pointer-events-auto'">
        <div class="flex items-center gap-3">
          <div class="flex items-center gap-2">
            <input
              type="checkbox"
              :checked="selectedFileIds.length > 0"
              @change="clearSelection"
              class="w-4 h-4 text-primary bg-white border-border rounded focus:ring-primary/50 focus:ring-2 focus:ring-offset-0 cursor-pointer"
            />
            <span class="text-sm font-medium text-text-primary">
              已选择 <span class="text-primary font-bold">{{ selectedFileIds.length }}</span> 个文件
            </span>
          </div>
        </div>
        <div class="flex items-center gap-2">
          <BaseButton
            variant="primary"
            icon="chart"
            :loading="batchPredicting"
            :disabled="batchPredicting || !hasPredictableFiles"
            @click="handleBatchPredict"
            size="sm"
          >
            批量预测
          </BaseButton>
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
        :data="files"
        :selectable="true"
        :selection="selectedFileIds"
        @selection-change="handleSelectionChange"
      >
        <template #file_name="{ value, row }">
          <div class="flex items-center gap-2">
            <SvgIcon name="file" :size="16" class="text-text-secondary shrink-0" />
            <span class="truncate max-w-[200px]">{{ value }}</span>
          </div>
        </template>
        <template #file_type="{ value }">
          <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-text-secondary uppercase">
            {{ value }}
          </span>
        </template>
        <template #file_size="{ value }">
          {{ formatSize(value) }}
        </template>
        <template #status="{ value }">
          <StatusBadge :type="value === 1 ? 'success' : 'error'" :label="value === 1 ? '解析成功' : '解析失败'" />
        </template>
        <template #actions="{ row }">
          <div class="flex items-center gap-2">
            <button
              class="p-1.5 rounded hover:bg-primary-light text-text-secondary hover:text-primary transition-base cursor-pointer"
              title="发起预测"
              @click="startPredict(row)"
              :disabled="row.status !== 1"
              :class="{ 'opacity-40 cursor-not-allowed': row.status !== 1 }"
            >
              <span style="font-size: 12px;">预测</span>
            </button>
            <button
              class="p-1.5 rounded hover:bg-danger-light text-text-secondary hover:text-danger transition-base cursor-pointer"
              title="删除"
              @click="handleDelete(row)"
            >
              <SvgIcon name="trash" :size="15" />
            </button>
          </div>
        </template>
      </BaseTable>
    </BaseCard>

    <!-- Upload Result Modal -->
    <BaseModal v-model="showResult" title="上传结果" width="md">
      <div v-if="uploadResults.length > 0" class="space-y-3">
        <!-- Batch summary -->
        <div class="flex items-center gap-3 p-3 rounded-lg" :class="batchFailedCount > 0 ? 'bg-warning-light' : 'bg-secondary-light'">
          <SvgIcon :name="batchFailedCount > 0 ? 'warning' : 'check'" :size="20" :class="batchFailedCount > 0 ? 'text-warning' : 'text-secondary'" />
          <span class="text-sm font-medium" :class="batchFailedCount > 0 ? 'text-warning' : 'text-secondary'">
            上传完成：成功 {{ batchSuccessCount }} 个，失败 {{ batchFailedCount }} 个
          </span>
        </div>
        <!-- Per-file results -->
        <div v-for="(result, idx) in uploadResults" :key="idx" class="p-3 rounded-lg" :class="result.success ? 'bg-gray-50' : 'bg-danger-light/30'">
          <div class="flex items-center gap-2 mb-1">
            <SvgIcon :name="result.success ? 'check' : 'close'" :size="14" :class="result.success ? 'text-secondary' : 'text-danger'" />
            <span class="text-sm font-medium">{{ result.file }}</span>
          </div>
          <div v-if="result.success" class="text-xs text-text-secondary pl-5">
            {{ result.data.file_type?.toUpperCase() }} · {{ result.data.record_count }} 条记录 · {{ result.data.product_count }} 种商品
          </div>
          <div v-else class="text-xs text-danger pl-5">{{ result.error }}</div>
        </div>
      </div>
      <template #footer>
        <BaseButton variant="outline" @click="showResult = false">关闭</BaseButton>
        <BaseButton @click="showResult = false">确定</BaseButton>
      </template>
    </BaseModal>

    <!-- Single Predict Modal -->
    <BaseModal v-model="showPredict" title="发起预测" width="xl">
      <div class="space-y-4">
        <div class="flex items-center justify-between">
          <p class="text-sm text-text-secondary">
            文件 <span class="font-medium text-text-primary">{{ predictTarget?.file_name }}</span>
          </p>
          <div class="flex items-center gap-2">
            <label class="text-sm font-medium text-text-secondary">预测天数</label>
            <input
              v-model.number="predictDays"
              type="number"
              min="7"
              max="90"
              class="w-20 px-2 py-1.5 text-sm border border-border rounded bg-white focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base text-center"
            />
          </div>
        </div>

        <div v-if="loadingProducts" class="text-sm text-text-secondary py-12 text-center">加载商品列表...</div>
        <div v-else-if="predictProducts.length > 0" class="flex gap-3" style="height: 380px;">
          <!-- Left: All Products -->
          <div class="flex-1 border border-border rounded-lg flex flex-col overflow-hidden">
            <div class="px-3 py-2 bg-gray-50 border-b border-border flex items-center justify-between shrink-0">
              <span class="text-sm font-medium text-text-primary">全部商品（{{ predictProducts.length }}）</span>
              <button
                class="text-xs text-primary hover:underline cursor-pointer"
                @click="addAllProducts"
                :disabled="availableProducts.length === 0"
                :class="{ 'opacity-40 cursor-not-allowed': availableProducts.length === 0 }"
              >
                全部添加 &gt;&gt;
              </button>
            </div>
            <div class="overflow-y-auto flex-1">
              <table class="w-full text-sm">
                <thead class="bg-gray-50/80 sticky top-0">
                  <tr>
                    <th class="px-3 py-2 text-left font-medium text-text-secondary text-xs">商品名称</th>
                    <th class="px-3 py-2 text-left font-medium text-text-secondary text-xs w-24">分类</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-border">
                  <tr
                    v-for="product in availableProducts"
                    :key="product.id"
                    class="hover:bg-primary-light/20 cursor-pointer transition-base"
                    @click="addProduct(product.id)"
                  >
                    <td class="px-3 py-2 text-text-primary">{{ product.product_name }}</td>
                    <td class="px-3 py-2">
                      <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-text-secondary">
                        {{ product.category }}
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
              <div v-if="availableProducts.length === 0" class="py-8 text-center text-xs text-text-secondary">
                所有商品已添加到右侧
              </div>
            </div>
          </div>

          <!-- Arrow buttons -->
          <div class="flex flex-col items-center justify-center gap-2 shrink-0">
            <button
              class="w-8 h-8 rounded-full border border-border bg-white hover:bg-primary-light flex items-center justify-center text-primary cursor-pointer transition-base disabled:opacity-30 disabled:cursor-not-allowed"
              @click="addAllProducts"
              :disabled="availableProducts.length === 0"
              title="全部添加"
            >&gt;&gt;</button>
            <button
              class="w-8 h-8 rounded-full border border-border bg-white hover:bg-danger-light flex items-center justify-center text-danger cursor-pointer transition-base disabled:opacity-30 disabled:cursor-not-allowed"
              @click="removeAllProducts"
              :disabled="selectedPredictProductIds.length === 0"
              title="全部移除"
            >&lt;&lt;</button>
          </div>

          <!-- Right: Selected Products -->
          <div class="flex-1 border border-primary/30 rounded-lg flex flex-col overflow-hidden bg-primary-light/5">
            <div class="px-3 py-2 bg-primary-light/15 border-b border-primary/20 flex items-center justify-between shrink-0">
              <span class="text-sm font-medium text-primary">待预测商品（{{ selectedPredictProductIds.length }}）</span>
              <button
                class="text-xs text-danger hover:underline cursor-pointer"
                @click="removeAllProducts"
                :disabled="selectedPredictProductIds.length === 0"
                :class="{ 'opacity-40 cursor-not-allowed': selectedPredictProductIds.length === 0 }"
              >
                &lt;&lt; 全部移除
              </button>
            </div>
            <div class="overflow-y-auto flex-1">
              <table class="w-full text-sm">
                <thead class="bg-primary-light/10 sticky top-0">
                  <tr>
                    <th class="px-3 py-2 text-left font-medium text-text-secondary text-xs">商品名称</th>
                    <th class="px-3 py-2 text-left font-medium text-text-secondary text-xs w-24">分类</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-primary/10">
                  <tr
                    v-for="product in selectedProducts"
                    :key="product.id"
                    class="hover:bg-danger-light/20 cursor-pointer transition-base"
                    @click="removeProduct(product.id)"
                  >
                    <td class="px-3 py-2 text-text-primary">{{ product.product_name }}</td>
                    <td class="px-3 py-2">
                      <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-primary-light/30 text-primary">
                        {{ product.category }}
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
              <div v-if="selectedPredictProductIds.length === 0" class="py-8 text-center text-xs text-text-secondary">
                从左侧点击商品添加到预测列表
              </div>
            </div>
          </div>
        </div>
        <div v-else class="text-sm text-text-secondary py-12 text-center border border-border rounded-lg">该文件无商品数据</div>
      </div>
      <template #footer>
        <BaseButton variant="outline" @click="showPredict = false">取消</BaseButton>
        <BaseButton :loading="predicting" :disabled="selectedPredictProductIds.length === 0" @click="confirmPredict">
          开始预测（{{ selectedPredictProductIds.length }} 种商品）
        </BaseButton>
      </template>
    </BaseModal>

    <!-- Batch Predict Modal -->
    <BaseModal v-model="showBatchPredict" title="批量预测" width="xl">
      <div class="space-y-4">
        <div class="flex items-center justify-between">
          <p class="text-sm text-text-secondary">
            将对选中的 <span class="font-medium text-text-primary">{{ predictableFileIds.length }}</span> 个文件依次执行预测
          </p>
          <div class="flex items-center gap-2">
            <label class="text-sm font-medium text-text-secondary">预测天数</label>
            <input
              v-model.number="batchPredictDays"
              type="number"
              min="7"
              max="90"
              class="w-20 px-2 py-1.5 text-sm border border-border rounded bg-white focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-base text-center"
            />
          </div>
        </div>

        <div v-if="loadingProducts" class="text-sm text-text-secondary py-12 text-center">加载商品列表...</div>
        <div v-else-if="predictProducts.length > 0" class="flex gap-3" style="height: 380px;">
          <!-- Left: All Products -->
          <div class="flex-1 border border-border rounded-lg flex flex-col overflow-hidden">
            <div class="px-3 py-2 bg-gray-50 border-b border-border flex items-center justify-between shrink-0">
              <span class="text-sm font-medium text-text-primary">全部商品（{{ predictProducts.length }}）</span>
              <button
                class="text-xs text-primary hover:underline cursor-pointer"
                @click="addAllProducts"
                :disabled="availableProducts.length === 0"
                :class="{ 'opacity-40 cursor-not-allowed': availableProducts.length === 0 }"
              >
                全部添加 &gt;&gt;
              </button>
            </div>
            <div class="overflow-y-auto flex-1">
              <table class="w-full text-sm">
                <thead class="bg-gray-50/80 sticky top-0">
                  <tr>
                    <th class="px-3 py-2 text-left font-medium text-text-secondary text-xs">商品名称</th>
                    <th class="px-3 py-2 text-left font-medium text-text-secondary text-xs w-24">分类</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-border">
                  <tr
                    v-for="product in availableProducts"
                    :key="product.id"
                    class="hover:bg-primary-light/20 cursor-pointer transition-base"
                    @click="addProduct(product.id)"
                  >
                    <td class="px-3 py-2 text-text-primary">{{ product.product_name }}</td>
                    <td class="px-3 py-2">
                      <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-100 text-text-secondary">
                        {{ product.category }}
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
              <div v-if="availableProducts.length === 0" class="py-8 text-center text-xs text-text-secondary">
                所有商品已添加到右侧
              </div>
            </div>
          </div>

          <!-- Arrow buttons -->
          <div class="flex flex-col items-center justify-center gap-2 shrink-0">
            <button
              class="w-8 h-8 rounded-full border border-border bg-white hover:bg-primary-light flex items-center justify-center text-primary cursor-pointer transition-base disabled:opacity-30 disabled:cursor-not-allowed"
              @click="addAllProducts"
              :disabled="availableProducts.length === 0"
              title="全部添加"
            >&gt;&gt;</button>
            <button
              class="w-8 h-8 rounded-full border border-border bg-white hover:bg-danger-light flex items-center justify-center text-danger cursor-pointer transition-base disabled:opacity-30 disabled:cursor-not-allowed"
              @click="removeAllProducts"
              :disabled="selectedPredictProductIds.length === 0"
              title="全部移除"
            >&lt;&lt;</button>
          </div>

          <!-- Right: Selected Products -->
          <div class="flex-1 border border-primary/30 rounded-lg flex flex-col overflow-hidden bg-primary-light/5">
            <div class="px-3 py-2 bg-primary-light/15 border-b border-primary/20 flex items-center justify-between shrink-0">
              <span class="text-sm font-medium text-primary">待预测商品（{{ selectedPredictProductIds.length }}）</span>
              <button
                class="text-xs text-danger hover:underline cursor-pointer"
                @click="removeAllProducts"
                :disabled="selectedPredictProductIds.length === 0"
                :class="{ 'opacity-40 cursor-not-allowed': selectedPredictProductIds.length === 0 }"
              >
                &lt;&lt; 全部移除
              </button>
            </div>
            <div class="overflow-y-auto flex-1">
              <table class="w-full text-sm">
                <thead class="bg-primary-light/10 sticky top-0">
                  <tr>
                    <th class="px-3 py-2 text-left font-medium text-text-secondary text-xs">商品名称</th>
                    <th class="px-3 py-2 text-left font-medium text-text-secondary text-xs w-24">分类</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-primary/10">
                  <tr
                    v-for="product in selectedProducts"
                    :key="product.id"
                    class="hover:bg-danger-light/20 cursor-pointer transition-base"
                    @click="removeProduct(product.id)"
                  >
                    <td class="px-3 py-2 text-text-primary">{{ product.product_name }}</td>
                    <td class="px-3 py-2">
                      <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-primary-light/30 text-primary">
                        {{ product.category }}
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
              <div v-if="selectedPredictProductIds.length === 0" class="py-8 text-center text-xs text-text-secondary">
                从左侧点击商品添加到预测列表
              </div>
            </div>
          </div>
        </div>
        <div v-else class="text-sm text-text-secondary py-12 text-center border border-border rounded-lg">所选文件无商品数据</div>
      </div>
      <template #footer>
        <BaseButton variant="outline" @click="showBatchPredict = false">取消</BaseButton>
        <BaseButton :loading="batchPredicting" :disabled="selectedPredictProductIds.length === 0" @click="confirmBatchPredict">
          {{ batchPredicting ? `预测中 (${batchPredictProgress.current}/${batchPredictProgress.total})...` : `开始批量预测（${selectedPredictProductIds.length} 种商品）` }}
        </BaseButton>
      </template>
    </BaseModal>

    <!-- Confirm Dialog -->
    <ConfirmDialog ref="confirmDialogRef" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import PageHeader from '@/components/PageHeader.vue'
import BaseCard from '@/components/BaseCard.vue'
import BaseTable from '@/components/BaseTable.vue'
import BaseButton from '@/components/BaseButton.vue'
import BaseModal from '@/components/BaseModal.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import FileUploader from '@/components/FileUploader.vue'
import SvgIcon from '@/components/SvgIcon.vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import { getUploadFiles, uploadFile, deleteFile, batchDeleteFiles, createPrediction, getProductsByFile } from '@/api/index.js'

const router = useRouter()
const files = ref([])
const confirmDialogRef = ref(null)

// Upload state
const showResult = ref(false)
const uploadResults = ref([])
const uploading = ref(false)
const uploadProgress = ref({ current: 0, total: 0 })

// Batch selection
const selectedFileIds = ref([])
const batchDeleting = ref(false)

// Single predict
const showPredict = ref(false)
const predictTarget = ref(null)
const predictDays = ref(30)
const predicting = ref(false)

// Batch predict
const showBatchPredict = ref(false)
const batchPredictDays = ref(30)
const batchPredicting = ref(false)
const batchPredictProgress = ref({ current: 0, total: 0 })

// Product selection (used by both single and batch predict)
const predictProducts = ref([])
const selectedPredictProductIds = ref([])
const loadingProducts = ref(false)

const columns = [
  { key: 'file_name', label: '文件名' },
  { key: 'file_type', label: '类型', width: 'w-20' },
  { key: 'file_size', label: '大小', width: 'w-24' },
  { key: 'record_count', label: '记录数', width: 'w-20', align: 'right' },
  { key: 'product_count', label: '商品数', width: 'w-20', align: 'right' },
  { key: 'status', label: '状态', width: 'w-24' },
  { key: 'upload_time', label: '上传时间' },
  { key: 'actions', label: '操作', width: 'w-24', align: 'center' },
]

// Computed
const batchSuccessCount = computed(() => uploadResults.value.filter(r => r.success).length)
const batchFailedCount = computed(() => uploadResults.value.filter(r => !r.success).length)

const predictableFileIds = computed(() => {
  return selectedFileIds.value.filter(id => {
    const file = files.value.find(f => f.id === id)
    return file && file.status === 1
  })
})

const hasPredictableFiles = computed(() => predictableFileIds.value.length > 0)

// Dual-panel product selection
const availableProducts = computed(() =>
  predictProducts.value.filter(p => !selectedPredictProductIds.value.includes(p.id))
)
const selectedProducts = computed(() =>
  predictProducts.value.filter(p => selectedPredictProductIds.value.includes(p.id))
)

function formatSize(bytes) {
  if (!bytes) return '-'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(1) + ' MB'
}

// Selection handlers
function handleSelectionChange(newSelection) {
  selectedFileIds.value = newSelection
}

function clearSelection() {
  selectedFileIds.value = []
}

// 上传数据
async function handleUpload(fileOrFiles) {
  const fileList = Array.isArray(fileOrFiles) ? fileOrFiles : [fileOrFiles]
  if (fileList.length === 0) return

  uploading.value = true
  uploadProgress.value = { current: 0, total: fileList.length }
  uploadResults.value = []

  for (let i = 0; i < fileList.length; i++) {
    uploadProgress.value.current = i + 1
    try {
      const result = await uploadFile(fileList[i])
      uploadResults.value.push({ file: fileList[i].name, success: true, data: result })
    } catch (err) {
      uploadResults.value.push({ file: fileList[i].name, success: false, error: err.message })
    }
  }

  uploading.value = false
  showResult.value = true
  files.value = await getUploadFiles()
}

// Single delete
async function handleDelete(row) {
  const confirmed = await confirmDialogRef.value?.open(
    '确认删除',
    `确定要删除文件 "${row.file_name}" 吗？此操作不可撤销。`,
    { confirmText: '删除', cancelText: '取消', confirmVariant: 'danger', width: 'sm' }
  )
  if (!confirmed) return

  await deleteFile(row.id)
  files.value = await getUploadFiles()
}

// Batch delete
async function handleBatchDelete() {
  if (selectedFileIds.value.length === 0) return

  const selectedFiles = files.value.filter(f => selectedFileIds.value.includes(f.id))
  const fileNames = selectedFiles.map(f => `"${f.file_name}"`).join('、')

  const confirmed = await confirmDialogRef.value?.open(
    '确认批量删除',
    `确定要删除以下 ${selectedFileIds.value.length} 个文件吗？此操作不可撤销。\n\n${fileNames}`,
    { confirmText: '批量删除', cancelText: '取消', confirmVariant: 'danger', width: 'md' }
  )
  if (!confirmed) return

  batchDeleting.value = true
  try {
    await batchDeleteFiles(selectedFileIds.value)
    files.value = files.value.filter(f => !selectedFileIds.value.includes(f.id))
    selectedFileIds.value = []
  } catch (error) {
    console.error('批量删除文件失败:', error)
    alert(`批量删除失败: ${error.message}`)
  } finally {
    batchDeleting.value = false
  }
}

// Single predict
async function startPredict(row) {
  if (row.status !== 1) return
  predictTarget.value = row
  predictDays.value = 30
  showPredict.value = true

  // Load products for this file
  loadingProducts.value = true
  try {
    predictProducts.value = await getProductsByFile(row.id)
    // Auto-select beverages if file has category column
    const beverages = predictProducts.value.filter(p => p.category === '饮料')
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
}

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

async function confirmPredict() {
  predicting.value = true
  try {
    const productIds = selectedPredictProductIds.value.length > 0 ? selectedPredictProductIds.value : null
    const task = await createPrediction(predictTarget.value.id, predictDays.value, productIds)
    showPredict.value = false
    router.push(`/home/predict/${task.id}`)
  } catch (error) {
    console.error('预测失败:', error)
    alert(`预测失败: ${error.message}`)
  } finally {
    predicting.value = false
  }
}

// Batch predict
async function handleBatchPredict() {
  if (!hasPredictableFiles.value) return
  batchPredictDays.value = 30
  showBatchPredict.value = true

  // Load products from all selected files (deduplicated)
  loadingProducts.value = true
  try {
    const allProducts = []
    const seenIds = new Set()
    for (const fileId of predictableFileIds.value) {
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
}

async function confirmBatchPredict() {
  const fileIds = predictableFileIds.value
  batchPredicting.value = true
  batchPredictProgress.value = { current: 0, total: fileIds.length }
  const productIds = selectedPredictProductIds.value.length > 0 ? selectedPredictProductIds.value : null

  for (let i = 0; i < fileIds.length; i++) {
    batchPredictProgress.value.current = i + 1
    try {
      await createPrediction(fileIds[i], batchPredictDays.value, productIds)
    } catch (error) {
      const file = files.value.find(f => f.id === fileIds[i])
      console.error(`文件 "${file?.file_name}" 预测失败:`, error)
    }
  }

  batchPredicting.value = false
  showBatchPredict.value = false
  selectedFileIds.value = []

  // Jump to history page to see all new tasks
  router.push('/home/history')
}

onMounted(async () => {
  files.value = await getUploadFiles()
})
</script>
