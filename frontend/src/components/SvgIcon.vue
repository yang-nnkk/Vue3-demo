<template>
  <svg
    :viewBox="iconData?.viewBox || '0 0 24 24'"
    :width="size"
    :height="size"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    class="inline-block shrink-0"
    :class="className"
  >
    <path
      v-for="(p, i) in iconData?.paths || []"
      :key="i"
      :d="p.d"
      :stroke="p.stroke ? 'currentColor' : 'none'"
      :fill="p.fill ? 'currentColor' : 'none'"
      :stroke-width="p.stroke ? strokeWidth : 0"
      stroke-linecap="round"
      stroke-linejoin="round"
    />
  </svg>
</template>

<script setup>
import icons from '@/icons/index.js'
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, required: true },
  size: { type: [Number, String], default: 20 },
  strokeWidth: { type: [Number, String], default: 1.8 },
  className: { type: String, default: '' },
})

const iconData = computed(() => icons[props.name])
</script>
