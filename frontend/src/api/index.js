/**
 * 后端 API 封装：统一的请求方法 + 所有接口函数。
 * 开发环境通过 Vite proxy 将 /api 转发到 http://localhost:5000/api。
 */

const BASE = "/api";

/** 统一请求封装：发请求、解析 JSON、非 0 code 抛错。 */
async function request(method, path, { body, params } = {}) {
    let url = BASE + path;

    // 拼接 query string（过滤空值）
    if (params) {
        const qs = new URLSearchParams(
            Object.entries(params).filter(([, v]) => v !== undefined && v !== "")
        ).toString();
        if (qs) url += "?" + qs;
    }

    const options = { method, headers: {} };

    if (body instanceof FormData) {
        options.body = body;  // 文件上传不设 Content-Type，浏览器自动加 boundary
    } else if (body) {
        options.headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(body);
    }

    // 发送fetch请求
    const res = await fetch(url, options);

    // 检查响应是否为 JSON，避免 HTML 错误页导致解析失败
    const contentType = res.headers.get("content-type") || "";
    if (!contentType.includes("application/json")) {
        const text = await res.text();
        throw new Error(`服务器错误 (${res.status}): ${text.slice(0, 200)}`);
    }

    const json = await res.json();

    if (json.code !== 0) {
        throw new Error(json.msg || "请求失败");
    }
    return json.data;
}

// ── 文件接口 ─────────────────────────────────────────────────────────────────

/** 获取已上传文件列表，可传 limit 限制条数 */
export function getUploadFiles(params = {}) {
    return request("GET", "/files", { params });
}

/** 上传 Excel/CSV 文件，支持附加 remark 备注 */
export function uploadFile(file, remark = "") {
    const form = new FormData();
    form.append("file", file);
    if (remark) form.append("remark", remark);
    return request("POST", "/files/upload", { body: form });
}

/** 删除指定上传文件 */
export function deleteFile(id) {
    return request("DELETE", `/files/${id}`);
}

/** 批量删除上传文件 */
export function batchDeleteFiles(fileIds) {
    return request("DELETE", "/files/batch-delete", {
        body: { file_ids: fileIds }
    });
}

/** 批量上传多个文件，逐个上传并收集结果 */
export async function batchUploadFiles(files, remark = "") {
    const results = [];
    for (const file of files) {
        try {
            const result = await uploadFile(file, remark);
            results.push({ file: file.name, success: true, data: result });
        } catch (err) {
            results.push({ file: file.name, success: false, error: err.message });
        }
    }
    return results;
}

// ── 商品接口 ─────────────────────────────────────────────────────────────────

/** 获取所有商品列表 */
export function getProducts() {
    return request("GET", "/products");
}

/** 获取指定文件涉及的商品列表 */
export function getProductsByFile(fileId) {
    return request("GET", `/products/by-file/${fileId}`);
}

// ── 销售数据接口 ─────────────────────────────────────────────────────────────

/** 获取销售数据，支持筛选参数 */
export function getSalesData(params = {}) {
    return request("GET", "/sales", { params });
}

// ── 预测任务接口 ─────────────────────────────────────────────────────────────

/** 获取预测任务列表，支持按状态/类型筛选 */
export function getPredictionTasks(params = {}) {
    return request("GET", "/tasks", { params });
}

/** 获取单个任务详情 */
export function getTask(taskId) {
    return request("GET", `/tasks/${taskId}`);
}

/** 创建单次预测（基于单个文件），可选传入 productIds 指定预测商品 */
export function createPrediction(fileId, predictDays = 30, productIds = null) {
    const body = { file_id: fileId, predict_days: predictDays };
    if (productIds && productIds.length > 0) body.product_ids = productIds;
    return request("POST", "/tasks/predict", { body });
}

/** 创建合并预测（合并多个文件的数据），可选传入 productIds 指定预测商品 */
export function createMergePrediction(fileIds, predictDays = 30, productIds = null) {
    const body = { file_ids: fileIds, predict_days: predictDays };
    if (productIds && productIds.length > 0) body.product_ids = productIds;
    return request("POST", "/tasks/merge-predict", { body });
}

/** 删除预测任务 */
export function deleteTask(taskId) {
    return request("DELETE", `/tasks/${taskId}/delete`);
}

/** 重命名预测任务 */
export function renameTask(taskId, taskName) {
    return request("PUT", `/tasks/${taskId}/rename`, {
        body: { task_name: taskName }
    });
}

/** 批量删除预测任务 */
export function batchDeleteTasks(taskIds) {
    return request("DELETE", `/tasks/batch-delete`, {
        body: { task_ids: taskIds }
    });
}

/** 导出预测结果为 CSV 或 Excel，支持按商品分组 */
export async function exportTaskResults(taskId, format = 'csv', grouped = false) {
    const url = `${BASE}/tasks/${taskId}/export?format=${format}&grouped=${grouped}`;

    try {
        const response = await fetch(url);

        if (!response.ok) {
            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                const errorData = await response.json();
                throw new Error(errorData.msg || `导出失败: ${response.status}`);
            } else {
                throw new Error(`导出失败: ${response.status} ${response.statusText}`);
            }
        }

        // 从响应头提取文件名
        const contentDisposition = response.headers.get('content-disposition');
        let filename = `预测结果_任务${taskId}.${format}`;
        if (contentDisposition) {
            const match = contentDisposition.match(/filename="?(.+?)"?$/);
            if (match) filename = match[1];
        }

        // 触发浏览器下载
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = downloadUrl;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(downloadUrl);

        return { success: true, filename };
    } catch (error) {
        console.error('导出失败:', error);
        throw error;
    }
}

// ── 预测结果接口 ─────────────────────────────────────────────────────────────

/** 获取指定任务的预测结果（按商品分组） */
export function getPredictionResult(taskId) {
    return request("GET", `/tasks/${taskId}/result`);
}

// ── 仪表盘接口 ───────────────────────────────────────────────────────────────

/** 获取首页统计数字（文件数/商品数/任务数/记录数） */
export function getDashboardStats() {
    return request("GET", "/dashboard/stats");
}

/** 获取销售趋势数据（各商品日销量 + 占比），支持 range 参数 */
export function getSalesTrend(range = '365') {
    return request("GET", "/dashboard/trend", { params: { range } });
}
