/**
 * 开发用模拟数据：模拟饮料销售、上传文件、预测任务等。
 * 当后端未启动时，前端可用此数据调试界面。
 */

// 生成日期序列：从 startStr 开始，连续 days 天
function dateRange(startStr, days) {
  const dates = []
  const start = new Date(startStr)
  for (let i = 0; i < days; i++) {
    const d = new Date(start)
    d.setDate(d.getDate() + i)
    dates.push(d.toISOString().slice(0, 10))
  }
  return dates
}

// 生成带季节波动 + 趋势 + 随机噪声的销量数据
function generateSales(base, amplitude, noiseLevel, days) {
  const values = []
  for (let i = 0; i < days; i++) {
    const seasonal = Math.sin((i / 30) * Math.PI * 2) * amplitude
    const trend = i * 0.05
    const noise = (Math.random() - 0.5) * noiseLevel
    values.push(Math.max(1, Math.round(base + seasonal + trend + noise)))
  }
  return values
}

// ── 商品数据 ─────────────────────────────────────────────────────────────────

export const products = [
  { id: 1, product_name: '可口可乐', category: '饮料', first_appear_file_id: 1, create_time: '2025-01-01 10:00:00' },
  { id: 2, product_name: '冰红茶', category: '饮料', first_appear_file_id: 1, create_time: '2025-01-01 10:00:00' },
  { id: 3, product_name: '雪碧', category: '饮料', first_appear_file_id: 1, create_time: '2025-01-01 10:00:00' },
  { id: 4, product_name: '橙汁', category: '饮料', first_appear_file_id: 2, create_time: '2025-03-15 14:30:00' },
]

// ── 上传文件数据 ─────────────────────────────────────────────────────────────

export const uploadFiles = [
  {
    id: 1, file_name: '2025年Q1饮料销售数据.xlsx', file_path: '/uploads/2025Q1_sales.xlsx',
    file_type: 'xlsx', file_size: 125440, record_count: 270, product_count: 3,
    status: 1, error_msg: null, upload_time: '2025-04-01 09:15:23', remark: '第一季度汇总数据',
  },
  {
    id: 2, file_name: '2025年Q2饮料销售数据.csv', file_path: '/uploads/2025Q2_sales.csv',
    file_type: 'csv', file_size: 98720, record_count: 364, product_count: 4,
    status: 1, error_msg: null, upload_time: '2025-07-02 14:32:10', remark: '第二季度汇总数据',
  },
  {
    id: 3, file_name: '2025年7月销售数据.xlsx', file_path: '/uploads/202507_sales.xlsx',
    file_type: 'xlsx', file_size: 45320, record_count: 124, product_count: 4,
    status: 1, error_msg: null, upload_time: '2025-08-01 10:05:47', remark: '7月月度数据',
  },
]

// ── 销售数据（150天）─────────────────────────────────────────────────────────

const DAYS = 150
const dates = dateRange('2025-01-01', DAYS)

const salesByProduct = {
  '可口可乐': generateSales(80, 15, 12, DAYS),
  '冰红茶': generateSales(55, 20, 10, DAYS),
  '雪碧': generateSales(45, 10, 8, DAYS),
  '橙汁': generateSales(35, 12, 7, DAYS),
}

export const salesData = []
let salesId = 1
for (const [name, values] of Object.entries(salesByProduct)) {
  const product = products.find(p => p.product_name === name)
  values.forEach((qty, i) => {
    salesData.push({
      id: salesId++,
      file_id: i < 90 ? 1 : (i < 120 ? 2 : 3),
      product_id: product.id,
      product_name: name,
      sale_date: dates[i],
      sale_quantity: qty,
      sale_amount: +(qty * (3 + Math.random() * 2)).toFixed(2),
      create_time: dates[i] + ' 23:59:00',
    })
  })
}

// ── 预测任务 ─────────────────────────────────────────────────────────────────

export const predictionTasks = [
  {
    id: 1, task_name: '2025年Q1-Q2销售趋势预测', file_id: 2, prediction_type: 'single',
    predict_days: 30, product_count: 4,
    arima_params: '{"可口可乐":"(2,1,1)","冰红茶":"(1,1,1)","雪碧":"(1,1,2)","橙汁":"(2,1,1)"}',
    status: 1, error_msg: null, start_time: '2025-07-02 14:35:00',
    end_time: '2025-07-02 14:35:18', create_time: '2025-07-02 14:35:00',
  },
  {
    id: 2, task_name: '2025年全量数据合并预测', file_id: null, prediction_type: 'merge',
    predict_days: 30, product_count: 4,
    arima_params: '{"可口可乐":"(2,1,2)","冰红茶":"(1,1,1)","雪碧":"(2,1,1)","橙汁":"(1,1,2)"}',
    status: 1, error_msg: null, start_time: '2025-08-01 10:10:00',
    end_time: '2025-08-01 10:10:25', create_time: '2025-08-01 10:10:00',
  },
]

// ── 预测结果 ─────────────────────────────────────────────────────────────────

export const predictionResults = []
let resultId = 1

function generatePredictionResults(taskId, historyDays, forecastDays) {
  const startDate = '2025-01-01'
  const allDates = dateRange(startDate, historyDays + forecastDays)

  for (const product of products) {
    const name = product.product_name
    const actualValues = salesByProduct[name] || generateSales(50, 10, 8, historyDays)

    // 历史拟合：实际值 + 模型拟合值（接近实际值）
    for (let i = 0; i < historyDays; i++) {
      const actual = actualValues[i] || Math.round(50 + Math.random() * 20)
      const fitted = Math.max(1, actual + Math.round((Math.random() - 0.5) * 4))
      predictionResults.push({
        id: resultId++, task_id: taskId, product_id: product.id, product_name: name,
        date: allDates[i], actual_value: actual, predicted_value: fitted,
        lower_bound: Math.max(0, fitted - 8), upper_bound: fitted + 8,
        result_type: 'history', create_time: allDates[i] + ' 23:59:00',
      })
    }

    // 未来预测：带趋势和季节波动
    const lastActual = actualValues[historyDays - 1] || 50
    for (let i = 0; i < forecastDays; i++) {
      const trend = i * 0.3
      const seasonal = Math.sin(((historyDays + i) / 30) * Math.PI * 2) * 8
      const predicted = Math.max(1, Math.round(lastActual + trend + seasonal + (Math.random() - 0.5) * 5))
      predictionResults.push({
        id: resultId++, task_id: taskId, product_id: product.id, product_name: name,
        date: allDates[historyDays + i], actual_value: null, predicted_value: predicted,
        lower_bound: Math.max(0, predicted - 12 - i * 0.3), upper_bound: predicted + 12 + i * 0.3,
        result_type: 'forecast', create_time: allDates[historyDays + i] + ' 23:59:00',
      })
    }
  }
}

generatePredictionResults(1, 120, 30)
generatePredictionResults(2, DAYS, 30)

// ── 合并任务文件关联 ─────────────────────────────────────────────────────────

export const mergeTaskFiles = [
  { id: 1, task_id: 2, file_id: 1, create_time: '2025-08-01 10:10:00' },
  { id: 2, task_id: 2, file_id: 2, create_time: '2025-08-01 10:10:00' },
  { id: 3, task_id: 2, file_id: 3, create_time: '2025-08-01 10:10:00' },
]
