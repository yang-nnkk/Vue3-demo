<template>
    <div id="app">
        <div class="perspective-wrapper" style="perspective: 1200px;">
          <router-view v-slot="{ Component }">
            <transition :name="transitionName" mode="out-in">
              <component :is="Component" />
            </transition>
          </router-view>
        </div>
    </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const transitionName = computed(() => {
  return route.path === '/' ? 'no-anim' : 'global-page'
})
</script>

<style>
/* 无动画 */
.no-anim-enter-active,
.no-anim-leave-active {
  transition: none;
}

.no-anim-enter-from,
.no-anim-leave-to {
  opacity: 1;
  transform: none;
}

/* 翻书动画 */
.global-page-enter-active {
  transition: opacity .3s ease, transform 1.5s ease-out;
}

.global-page-leave-active {
  transition: opacity .2s ease;
}

.global-page-enter-from {
  opacity: 0;
  transform: rotateX(-90deg) scale(2.5);
}
.global-page-enter-to {
    opacity: 1;
    transform: rotateX(0) scale(1);   
}
.global-page-leave-from {
  opacity: 1;
}
.global-page-leave-to {
    opacity: 0;
}

.perspective-wrapper {
  width: 100%;
  height: 100%;
  position: relative;
}
</style>