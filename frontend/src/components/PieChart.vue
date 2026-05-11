<template>
  <div ref="chartRef" :style="{ height: height + 'px', width: '100%' }" />
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import { echartTheme, chartColors } from '@/design/theme.js'

const props = defineProps({
  title: { type: String, default: '' },
  data: { type: Array, default: () => [] }, // [{ name, value }]
  height: { type: Number, default: 320 },
})

const chartRef = ref(null)
let chart = null

function buildOption() {
  return {
    ...echartTheme,
    title: {
      text: props.title,
      ...echartTheme.title,
    },
    tooltip: {
      ...echartTheme.tooltip,
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)',
    },
    legend: {
      ...echartTheme.legend,
      orient: 'vertical',
      right: '5%',
      top: 'center',
    },
    color: chartColors,
    series: [
      {
        type: 'pie',
        radius: ['42%', '70%'],
        center: ['40%', '55%'],
        avoidLabelOverlap: true,
        itemStyle: {
          borderRadius: 6,
          borderColor: '#fff',
          borderWidth: 2,
        },
        label: {
          show: false,
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 14,
            fontWeight: 600,
            color: '#1E293B',
          },
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.1)',
          },
        },
        data: props.data,
      },
    ],
  }
}

function initChart() {
  if (!chartRef.value) return
  chart = echarts.init(chartRef.value)
  chart.setOption(buildOption())
}

function handleResize() {
  chart?.resize()
}

onMounted(() => {
  nextTick(initChart)
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  chart?.dispose()
  window.removeEventListener('resize', handleResize)
})

watch(() => props.data, () => {
  if (chart) chart.setOption(buildOption(), true)
}, { deep: true })
</script>
