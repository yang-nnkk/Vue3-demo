"""
首页仪表盘接口：提供统计数字和销售趋势数据。
GET /api/dashboard/stats  → 四个全局数字（文件数/商品数/任务数/记录数）
GET /api/dashboard/trend  → 各商品日销量趋势 + 销售占比饼图数据
                              ?range=30|90|180|365|all（默认365天）
"""
from __future__ import annotations
import logging
import math
from datetime import datetime, timedelta
from flask import Blueprint, request
from sqlalchemy import func

from extensions import db
from models.upload_file import UploadFile
from models.product import Product
from models.sales_data import SalesData
from models.prediction_task import PredictionTask
from utils.response import ok

logger = logging.getLogger("dashboard_routes")

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")

# 统计数字接口（GET /api/dashboard/stats）
@dashboard_bp.get("/stats")
def get_stats():
    """返回四个全局统计数字，显示在首页顶部的卡片上。"""
    stats = {
        "totalFiles":    UploadFile.query.count(),
        "totalProducts": Product.query.count(),
        "totalTasks":    PredictionTask.query.count(),
        "totalRecords":  SalesData.query.count(),
    }
    logger.info("Dashboard stats: %s", stats)
    return ok(stats)

# 销售趋势接口（GET /api/dashboard/trend）
@dashboard_bp.get("/trend")
def get_trend():
    """
    返回各商品的日销量趋势和占比数据（来自已完成的预测任务）。

    参数: ?range=30|90|180|365|all（默认365天）

    数据结构：
      dates   — 所有商品日期的并集（升序）
      series  — 每个商品一条线，data 数组与 dates 对齐，无数据补 0
      pieData — 各商品销售总量（降序，饼图用）
    """
    from models.prediction_result import PredictionResult
    from models.prediction_task import PredictionTask

    range_param = request.args.get("range", "365")

    # 从已完成的预测任务结果中取数据（只展示用户预测过的商品）
    query = db.session.query(
        PredictionResult.product_name,
        PredictionResult.date,
        func.sum(PredictionResult.actual_value).label("qty"),
    ).join(
        PredictionTask, PredictionResult.task_id == PredictionTask.id
    ).filter(
        PredictionTask.status == 1,            # 已完成的任务
        PredictionResult.result_type == "history",  # 只取历史数据
        PredictionResult.actual_value.isnot(None),
    )

    # 按时间范围过滤
    if range_param != "all":
        try:
            days = int(range_param)
            start_date = datetime.now().date() - timedelta(days=days)
            query = query.filter(PredictionResult.date >= start_date)
        except (ValueError, TypeError):
            pass

    rows = query.group_by(PredictionResult.product_name, PredictionResult.date) \
                .order_by(PredictionResult.date) \
                .all()

    if not rows:
        return ok({"dates": [], "series": [], "pieData": []})

    # {商品名 → {日期字符串 → 销量}}
    product_map: dict[str, dict] = {}
    all_dates: set = set()

    for r in rows:
        date_str = r.date.strftime("%Y-%m-%d")
        all_dates.add(date_str)
        if r.product_name not in product_map:
            product_map[r.product_name] = {}
        product_map[r.product_name][date_str] = int(math.ceil(float(r.qty)))

    # 日期并集排序
    sorted_dates = sorted(all_dates)

    # 构建折线图 series 和饼图 pieData
    series   = []
    pie_data = []
    for name, date_qty in product_map.items():
        data = [int(math.ceil(date_qty.get(d, 0.0))) for d in sorted_dates]
        series.append({"name": name, "data": data})
        pie_data.append({"name": name, "value": sum(data)})

    pie_data.sort(key=lambda x: x["value"], reverse=True)

    logger.info("趋势数据（来自预测结果）: %d 个商品，%d 个日期点",
                len(product_map), len(sorted_dates))
    return ok({"dates": sorted_dates, "series": series, "pieData": pie_data})
