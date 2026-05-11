<template>
  <div
    :class="[
      'relative border-2 rounded-lg transition-base cursor-pointer bg-white/90',
      isDragging
        ? 'border-primary bg-primary-light'
        : 'border-gray-300 bg-gray-50/50 hover:border-primary/50 hover:bg-primary-light/30',
    ]"
    @dragover.prevent="isDragging = true"
    @dragleave.prevent="isDragging = false"
    @drop.prevent="handleDrop"
    @click="triggerInput"
  >
    <input
      ref="fileInput"
      type="file"
      :accept="accept"
      :multiple="multiple"
      class="hidden"
      @change="handleFileChange"
    />
    <div class="flex flex-col items-center justify-center py-10 px-6">
      <div :class="['p-3 rounded-full mb-3', isDragging ? 'bg-primary/10' : 'bg-gray-100']">
        <SvgIcon name="upload" :size="28" :class="isDragging ? 'text-primary' : 'text-text-secondary'" />
      </div>
      <p class="text-sm font-medium text-text-primary">
        将文件{{ multiple ? '（支持多选）' : '' }}拖拽至此处，或 <span class="text-primary">点击上传</span>
      </p>
      <p class="mt-1.5 text-xs text-text-secondary">
        支持 {{ acceptLabel }} 格式文件
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import SvgIcon from './SvgIcon.vue'

const props = defineProps({
  accept: { type: String, default: '.xlsx,.xls,.csv' },
  multiple: { type: Boolean, default: true },
})

const emit = defineEmits(['file-selected'])

const fileInput = ref(null)
const isDragging = ref(false)

const acceptLabel = computed(() =>
  props.accept.replace(/\./g, '').toUpperCase().replace(/,/g, ' / ')
)

function triggerInput() {
  fileInput.value?.click()
}

function handleFileChange(e) {
  const fileList = e.target.files
  if (fileList && fileList.length > 0) {
    const files = Array.from(fileList)
    emit('file-selected', props.multiple ? files : files[0])
    e.target.value = ''
  }
}

function handleDrop(e) {
  isDragging.value = false
  const fileList = e.dataTransfer?.files
  if (fileList && fileList.length > 0) {
    const files = Array.from(fileList)
    emit('file-selected', props.multiple ? files : files[0])
  }
}
</script>
