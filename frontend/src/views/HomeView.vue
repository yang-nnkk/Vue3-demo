<template>
  <div class="min-h-screen bg-background flex flex-col">
    <!-- Top Navigation -->
    <header class="bg-surface border-b border-border fixed top-0 left-0 right-0 z-40 transform-gpu will-change-transform">
      <div class="max-w-7xl mx-auto px-6">
        <div class="flex items-center justify-between h-14">
          <!-- Logo -->
          <router-link to="/" class="flex items-center gap-2.5 shrink-0">
            <div class="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
              <SvgIcon name="trendUp" :size="18" class="text-white" :stroke-width="2.2" />
            </div>
            <span class="text-base font-semibold text-text-primary tracking-tight">饮料销售预测</span>
          </router-link>

          <!-- Nav Links -->
          <nav class="flex items-center gap-1">
            <router-link
              v-for="item in navItems"
              :key="item.name"
              :to="item.path"
              :class="[
                'flex items-center gap-1.5 px-3 py-1.5 rounded text-sm font-medium transition-base',
                isActive(item.path)
                  ? 'bg-primary-light text-primary'
                  : 'text-text-secondary hover:bg-gray-100 hover:text-text-primary',
              ]"
            >
              <SvgIcon :name="item.meta.icon" :size="16" />
              <span>{{ item.meta.title }}</span>
            </router-link>
          </nav>
        </div>
      </div>
    </header>

    <!-- Page Content -->
    <main class="flex-1 overflow-hidden">
      <div class="max-w-7xl mx-auto px-6 pt-14 pb-6 h-full">
        <router-view v-slot="{ Component }">
          <transition name="page" mode="out-in">
              <component :is="Component" />
          </transition>
        </router-view>
      </div>
    </main>

    <!-- Footer -->
    <footer class="border-t border-border bg-surface">
      <div class="max-w-7xl mx-auto px-6 py-3">
        <p class="text-xs text-text-secondary text-center">
          基于 Vue3 + Flask + ARIMA 的超市饮料销售预测系统
        </p>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { useRoute } from 'vue-router'
import { navItems } from '@/router/index.js'
import SvgIcon from '@/components/SvgIcon.vue'

const route = useRoute()

function isActive(path) {
  return route.path === path
}
</script>

<style>


.page-leave-active {
  transition: opacity .3s ease;
}
.page-enter-active {
    transition: opacity .3s ease;
}
.page-enter-from {
  opacity: 0;
}
.page-enter-to {
  opacity: 1;
}

.page-leave-from {
  opacity: 1;
}

.page-leave-to {
  opacity: 0;
}

/* 优化header渲染 */
.transform-gpu {
  transform: translateZ(0);
  backface-visibility: hidden;
}
</style>
