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
  values: { type: Array, default: () => [] },
  seriesName: { type: String, default: '销售数量' },
  color: { type: String, default: chartColors[0] },
  height: { type: Number, default: 320 },
  smooth: { type: Boolean, default: true },
  // 交互选项
  enableClick: { type: Boolean, default: false },
  enableZoom: { type: Boolean, default: false },
  enableLegend: { type: Boolean, default: true },
})

const emit = defineEmits(['click'])

const chartRef = ref(null)
let chart = null

function buildOption() {
  const option = {
    // 图表主题
    ...echartTheme,
    // 标题
    title: {
      text: props.title,
      ...echartTheme.title,
    },
    // 提示框
    tooltip: {
      ...echartTheme.tooltip,
      trigger: 'axis',
    },
    // 网格
    grid: echartTheme.grid,
    xAxis: {
      type: 'category',
      data: props.dates,
      ...echartTheme.xAxis,
      boundaryGap: false,
    },
    // y轴
    yAxis: {
      type: 'value',
      ...echartTheme.yAxis,
    },
    // 数据系列
    series: [
      {
        name: props.seriesName,
        type: 'line',
        data: props.values,
        smooth: props.smooth,
        symbol: 'none',
        lineStyle: { width: 1, color: props.color },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: props.color + '25' },
            { offset: 1, color: props.color + '05' },
          ]),
        },
        itemStyle: { color: props.color },
      },
    ],
  }

  // 图例
  if (props.enableLegend) {
    option.legend = {
      ...echartTheme.legend,
      top: 10,
      right: 20,
    }
  }

  // 缩放
  if (props.enableZoom) {
    option.dataZoom = [
      {
        type: 'slider',
        show: true,
        xAxisIndex: 0,
        start: 0,
        end: 100,
        height: 20,
        bottom: 10,
      },
      {
        type: 'inside',
        xAxisIndex: 0,
        zoomOnMouseWheel: true,
        moveOnMouseMove: true,
      }
    ]
  }

  return option
}

function initChart() {
  if (!chartRef.value) return
  chart = echarts.init(chartRef.value)
  chart.setOption(buildOption())

  // 绑定点击事件
  if (props.enableClick) {
    chart.on('click', (params) => {
      if (params.componentType === 'series') {
        emit('click', {
          dataIndex: params.dataIndex,
          seriesName: params.seriesName,
          value: params.value,
          date: props.dates[params.dataIndex],
          name: params.name,
        })
      }
    })
  }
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

watch(() => [props.dates, props.values, props.title], () => {
  if (chart) chart.setOption(buildOption(), true)
}, { deep: true })
</script>
