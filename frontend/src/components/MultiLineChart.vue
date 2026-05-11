<template>
  <div ref="chartRef" :style="{ height: height + 'px', width: '100%' }" />
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import { echartTheme, chartColors } from '@/design/theme.js'

const props = defineProps({
  title: { type: String, default: '' },
  dates: { type: Array, default: () => [] },
  series: { type: Array, default: () => [] }, // [{ name, data }]
  height: { type: Number, default: 340 },
  smooth: { type: Boolean, default: true },
})

const chartRef = ref(null)
let chart = null

function buildOption() {
  const dateCount = props.dates.length
  // 根据数据量自动调整 x 轴标签密度
  const labelInterval = dateCount > 180 ? Math.ceil(dateCount / 12) : dateCount > 90 ? Math.ceil(dateCount / 10) : 'auto'
  const rotate = dateCount > 90 ? 45 : 0

  return {
    ...echartTheme,
    color: chartColors,
    title: {
      text: props.title,
      ...echartTheme.title,
    },
    tooltip: {
      ...echartTheme.tooltip,
      trigger: 'axis',
    },
    legend: {
      ...echartTheme.legend,
      data: props.series.map(s => s.name),
      top: 28,
    },
    grid: { ...echartTheme.grid, top: 70, bottom: rotate ? 50 : 30 },
    xAxis: {
      type: 'category',
      data: props.dates,
      ...echartTheme.xAxis,
      boundaryGap: false,
      axisLabel: {
        ...echartTheme.xAxis?.axisLabel,
        interval: labelInterval,
        rotate: rotate,
      },
    },
    yAxis: {
      type: 'value',
      ...echartTheme.yAxis,
    },
    series: props.series.map((s, i) => ({
      name: s.name,
      type: 'line',
      data: s.data,
      smooth: props.smooth,
      symbol: 'none',
      lineStyle: { width: 1, color: chartColors[i % chartColors.length] },
      itemStyle: { color: chartColors[i % chartColors.length] },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: chartColors[i % chartColors.length] + '18' },
          { offset: 1, color: chartColors[i % chartColors.length] + '03' },
        ]),
      },
    })),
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

watch(() => [props.dates, props.series, props.title], () => {
  if (chart) chart.setOption(buildOption(), true)
}, { deep: true })
</script>
