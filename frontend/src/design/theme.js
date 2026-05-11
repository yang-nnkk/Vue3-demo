/**
 * 全局主题配置：图表配色、ECharts 样式、状态映射。
 * 所有页面共用，修改一处即可全局生效。
 */

// 图表配色板（按顺序分配给折线/柱状系列）
export const chartColors = [
  '#4F6EF7', // 主色蓝
  '#10B981', // 翠绿
  '#F59E0B', // 琥珀
  '#EF4444', // 红色
  '#8B5CF6', // 紫色
  '#06B6D4', // 青色
  '#F97316', // 橙色
  '#EC4899', // 粉色
]

// ECharts 全局样式（标题、图例、提示框、坐标轴）
export const echartTheme = {
  color: chartColors,
  backgroundColor: 'transparent',
  textStyle: {
    fontFamily: 'Inter, PingFang SC, Microsoft YaHei, sans-serif',
    color: '#64748B',
    fontSize: 12,
  },
  title: {
    textStyle: { color: '#1E293B', fontSize: 15, fontWeight: 600 },
  },
  legend: {
    textStyle: { color: '#64748B', fontSize: 12 },
    icon: 'roundRect',
    itemWidth: 12,
    itemHeight: 8,
    itemGap: 20,
  },
  tooltip: {
    backgroundColor: '#FFFFFF',
    borderColor: '#E5E7EB',
    borderWidth: 1,
    textStyle: { color: '#1E293B', fontSize: 13 },
    extraCssText: 'box-shadow: 0 4px 14px rgba(0,0,0,0.08); border-radius: 8px;',
  },
  grid: {
    left: '3%', right: '4%', bottom: '3%', top: 60,
    containLabel: true,
  },
  xAxis: {
    axisLine: { lineStyle: { color: '#E5E7EB' } },
    axisTick: { show: false },
    axisLabel: { color: '#64748B', fontSize: 11 },
    splitLine: { show: false },
  },
  yAxis: {
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { color: '#64748B', fontSize: 11 },
    splitLine: { lineStyle: { color: '#F1F5F9', type: 'dashed' } },
  },
}

// 通用状态样式（绿=成功，红=失败，黄=警告，蓝=进行中）
export const statusConfig = {
  success: { label: '成功', bg: 'bg-secondary-light', text: 'text-secondary', dot: 'bg-secondary' },
  error:   { label: '失败', bg: 'bg-danger-light', text: 'text-danger', dot: 'bg-danger' },
  warning: { label: '警告', bg: 'bg-warning-light', text: 'text-warning', dot: 'bg-warning' },
  info:    { label: '进行中', bg: 'bg-primary-light', text: 'text-primary', dot: 'bg-primary' },
}

// 预测任务状态码 → 状态配置
export const taskStatusMap = {
  0: { key: 'info', label: '进行中' },
  1: { key: 'success', label: '已完成' },
  2: { key: 'error', label: '失败' },
}

// 文件解析状态码 → 状态配置
export const fileStatusMap = {
  0: { key: 'error', label: '解析失败' },
  1: { key: 'success', label: '解析成功' },
}
