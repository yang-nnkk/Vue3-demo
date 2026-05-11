<template>
  <div class="mb-6">
    <h1 class="text-xl font-semibold text-text-white">{{ title }}</h1>
    <p v-if="description" class="mt-1 text-sm text-text-white">{{ description }}</p>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
})
</script>
