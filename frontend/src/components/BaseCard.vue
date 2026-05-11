<template>
  <div
    :class="[
      'bg-surface rounded-lg border border-border shadow-card',
      hover ? 'hover:shadow-card-hover transition-base' : '',
      padding ? 'p-5' : '',
    ]"
  >
    <!-- Card Header -->
    <div v-if="title || $slots.headerExtra" class="flex items-center justify-between mb-4" :class="!padding ? 'px-5 pt-5' : ''">
      <h3 class="text-sm font-semibold text-text-primary">{{ title }}</h3>
      <slot name="headerExtra" />
    </div>
    <!-- Card Body -->
    <div :class="!padding && !title ? '' : (!padding ? 'px-5 pb-5' : '')">
      <slot />
    </div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, default: '' },
  hover: { type: Boolean, default: false },
  padding: { type: Boolean, default: true },
})
</script>
