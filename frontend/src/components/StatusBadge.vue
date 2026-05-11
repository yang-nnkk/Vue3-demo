<template>
  <span
    :class="[
      'inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium',
      config.bg,
      config.text,
    ]"
  >
    <span :class="['w-1.5 h-1.5 rounded-full', config.dot]" />
    {{ label || config.label }}
  </span>
</template>

<script setup>
import { computed } from 'vue'
import { statusConfig } from '@/design/theme.js'

const props = defineProps({
  type: { type: String, default: 'info', validator: v => ['success', 'error', 'warning', 'info'].includes(v) },
  label: { type: String, default: '' },
})

const config = computed(() => statusConfig[props.type] || statusConfig.info)
</script>
