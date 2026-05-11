<template>
  <button
    :type="htmlType"
    :disabled="disabled || loading"
    :class="[
      'inline-flex items-center justify-center gap-2 font-medium rounded transition-base cursor-pointer',
      'focus:outline-none focus:ring-2 focus:ring-primary/30 focus:ring-offset-1',
      'disabled:opacity-50 disabled:cursor-not-allowed',
      sizeClasses,
      variantClasses,
    ]"
    @click="$emit('click', $event)"
  >
    <span v-if="loading" class="animate-spin">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
        <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" stroke-linecap="round" class="opacity-25" />
        <path d="M4 12a8 8 0 018-8" stroke="currentColor" stroke-width="3" stroke-linecap="round" class="opacity-75" />
      </svg>
    </span>
    <SvgIcon v-if="icon && !loading" :name="icon" :size="iconSize" />
    <slot />
  </button>
</template>

<script setup>
import { computed } from 'vue'
import SvgIcon from './SvgIcon.vue'

const props = defineProps({
  variant: { type: String, default: 'primary', validator: v => ['primary', 'outline', 'danger', 'ghost', 'success'].includes(v) },
  size: { type: String, default: 'md', validator: v => ['sm', 'md', 'lg'].includes(v) },
  icon: { type: String, default: '' },
  loading: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  htmlType: { type: String, default: 'button' },
})

defineEmits(['click'])

const sizeClasses = computed(() => ({
  sm: 'px-3 py-1.5 text-xs',
  md: 'px-4 py-2 text-sm',
  lg: 'px-6 py-2.5 text-base',
}[props.size]))

const iconSize = computed(() => ({
  sm: 14, md: 16, lg: 18,
}[props.size]))

const variantClasses = computed(() => ({
  primary: 'bg-primary text-white hover:bg-primary-dark active:bg-primary-dark shadow-sm',
  outline: 'border border-border bg-white text-text-primary hover:bg-gray-50 active:bg-gray-100',
  danger: 'bg-danger text-white hover:bg-red-600 active:bg-red-700 shadow-sm',
  ghost: 'text-text-secondary hover:bg-gray-100 hover:text-text-primary active:bg-gray-200',
  success: 'bg-secondary text-white hover:bg-emerald-600 active:bg-emerald-700 shadow-sm',
}[props.variant]))
</script>
