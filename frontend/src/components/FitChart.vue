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
  actualValues: { type: Array, default: () => [] },
  predictedValues: { type: Array, default: () => [] },
  lowerBound: { type: Array, default: () => [] },
  upperBound: { type: Array, default: () => [] },
  splitIndex: { type: Number, default: -1 },
  height: { type: Number, default: 380 },
})

const chartRef = ref(null)
let chart = null
// 构建图表配置项
function buildOption() {
  const splitIdx = props.splitIndex >= 0
    ? props.splitIndex
    : props.actualValues.filter(v => v !== null).length

  // 置信区间宽度 = 上界 - 下界
  const bandWidth = props.lowerBound.map((low, i) => {
    const up = props.upperBound[i]
    if (up != null && low != null) return up - low
    return null
  })

  // 构建图表配置项
  return {
    ...echartTheme,
    title: {
      text: props.title,
      ...echartTheme.title,
    },
    tooltip: {
      ...echartTheme.tooltip,
      trigger: 'axis',
      // 自定义提示框内容，显示实际值、预测值和置信区间
      formatter(params) {
        if (!params || !params.length) return ''
        let html = `<div style="font-size:13px;font-weight:600;margin-bottom:6px">${params[0].axisValue}</div>`
        for (const p of params) {
          if (p.seriesName === '置信下界') continue
          if (p.seriesName === '置信区间') continue
          const dot = `<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${p.color};margin-right:6px"></span>`
          const val = p.value != null ? p.value : '-'
          html += `<div style="margin:3px 0">${dot}${p.seriesName}：${val}</div>`
        }
        // 显示置信区间
        const lowerParam = params.find(p => p.seriesName === '置信下界')
        if (lowerParam && lowerParam.value != null) {
          const idx = lowerParam.dataIndex
          const lower = props.lowerBound[idx]
          const upper = props.upperBound[idx]
          if (lower != null && upper != null) {
            html += `<div style="margin:3px 0;color:#94A3B8">置信区间：[${lower.toFixed(0)}, ${upper.toFixed(0)}]</div>`
          }
        }
        return html
      },
    },
    legend: {
      ...echartTheme.legend,
      data: ['实际销量', '预测/拟合值'],
      top: 10,
      right: 20,
    },
    grid: { ...echartTheme.grid, top: 75 },
    xAxis: {
      type: 'category',
      data: props.dates,
      ...echartTheme.xAxis,
      boundaryGap: false,
    },
    yAxis: {
      type: 'value',
      ...echartTheme.yAxis,
    },
    series: [
      // 置信下界（不可见，作为堆叠基准）
      {
        name: '置信下界',
        type: 'line',
        data: props.lowerBound,
        lineStyle: { opacity: 0 },
        areaStyle: { opacity: 0 },
        symbol: 'none',
        stack: 'confidence',
        z: 1,
        silent: true,
      },
      // 置信区间（填充色带）
      {
        name: '置信区间',
        type: 'line',
        data: bandWidth,
        lineStyle: { opacity: 0 },
        areaStyle: {
          color: chartColors[0] + '18',
        },
        symbol: 'none',
        stack: 'confidence',
        z: 1,
        silent: true,
      },
      // 实际销量线
      {
        name: '实际销量',
        type: 'line',
        data: props.actualValues,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 1, color: chartColors[0] },
        itemStyle: { color: chartColors[0] },
        z: 3,
      },
      // 预测/拟合值线
      {
        name: '预测/拟合值',
        type: 'line',
        data: props.predictedValues,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 1, color: chartColors[1], type: 'dashed' },
        itemStyle: { color: chartColors[1] },
        z: 3,
      },
      // 预测起点标记线
      ...(splitIdx > 0
        ? [
            {
              type: 'line',
              data: [],
              markLine: {
                silent: true,
                symbol: 'none',
                lineStyle: { color: '#F59E0B', type: 'dashed', width: 1.5 },
                label: {
                  formatter: '预测起点',
                  color: '#F59E0B',
                  fontSize: 11,
                  fontWeight: 500,
                  backgroundColor: '#FFFBEB',
                  padding: [3, 6],
                  borderRadius: 3,
                },
                data: [{ xAxis: splitIdx }],
              },
            },
          ]
        : []),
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

watch(
  () => [props.dates, props.actualValues, props.predictedValues],
  () => {
    if (chart) chart.setOption(buildOption(), true)
  },
  { deep: true }
)
</script>
