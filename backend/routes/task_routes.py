"""
预测任务接口：创建 ARIMA 预测、查询、删除、重命名、导出结果。
GET    /api/tasks                    → 任务列表
GET    /api/tasks/<id>               → 单个任务详情
POST   /api/tasks/predict            → 创建单次预测（异步，后台线程执行）
POST   /api/tasks/merge-predict      → 创建合并预测（异步，后台线程执行）
GET    /api/tasks/<id>/result        → 获取预测结果（按商品分组）
GET    /api/tasks/<id>/export        → 导出预测结果为 CSV/Excel
DELETE /api/tasks/<id>/delete        → 删除任务
DELETE /api/tasks/batch-delete       → 批量删除任务
PUT    /api/tasks/<id>/rename        → 重命名任务

注意：ARIMA 预测在后台线程中异步执行，前端通过轮询任务状态获取结果。
"""
from __future__ import annotations
import logging
import io
import json
import math
import threading
from datetime import datetime

import pandas as pd
from flask import Blueprint, request, current_app, send_file

from extensions import db
from models.prediction_task import PredictionTask
from models.prediction_result import PredictionResult
from models.merge_task_file import MergeTaskFile
from models.upload_file import UploadFile
from services.arima_service import run_arima_prediction
from utils.response import ok, fail, not_found

logger = logging.getLogger("task_routes")

task_bp = Blueprint("task", __name__, url_prefix="/api/tasks")


# ── 查询接口 ─────────────────────────────────────────────────────────────────
@task_bp.get("")
def list_tasks():
    """
    查询预测任务列表。
    可选参数: ?status=0|1|2, ?prediction_type=single|merge, ?limit=N
    返回按创建时间倒序排列。
    """
    status          = request.args.get("status")
    prediction_type = request.args.get("prediction_type")
    limit           = request.args.get("limit", type=int)

    query = PredictionTask.query

    if status is not None and status != "":
        query = query.filter(PredictionTask.status == int(status))
    if prediction_type:
        query = query.filter(PredictionTask.prediction_type == prediction_type)

    query = query.order_by(PredictionTask.create_time.desc())

    if limit:
        query = query.limit(limit)

    tasks = query.all()
    logger.info("查询任务列表: 条件=%s/%s，返回 %d 条",
                status or "全部", prediction_type or "全部", len(tasks))
    return ok([t.to_dict() for t in tasks])

# 获取单个任务详情（GET /api/tasks/<id>）
@task_bp.get("/<int:task_id>")
def get_task(task_id: int):
    """获取单个任务详情。"""
    task = PredictionTask.query.get(task_id)
    if not task:
        return not_found(f"预测任务 {task_id} 不存在")
    return ok(task.to_dict())

# 获取预测结果（GET /api/tasks/<id>/result），按商品分组返回历史拟合和未来预测数据
@task_bp.get("/<int:task_id>/result")
def get_task_result(task_id: int):
    """
    获取预测结果，按商品名分组。

    返回格式:
      [{product_id, product_name, history: [...], forecast: [...]}]
      history  — result_type='history'，含 actual_value 和 predicted_value
      forecast — result_type='forecast'，含 predicted_value + 95% 置信区间
    """
    task = PredictionTask.query.get(task_id)
    if not task:
        return not_found(f"预测任务 {task_id} 不存在")

    # 按商品+日期排序
    results = (
        PredictionResult.query
        .filter_by(task_id=task_id)
        .order_by(PredictionResult.product_id, PredictionResult.date)
        .all()
    )

    # 按商品名分组
    grouped: dict[str, dict] = {}
    for r in results:
        key = r.product_name
        if key not in grouped:
            grouped[key] = {
                "product_id":   r.product_id,
                "product_name": r.product_name,
                "history":      [],
                "forecast":     [],
            }
        grouped[key][r.result_type].append(r.to_dict())

    result_list = list(grouped.values())
    logger.info("任务 %d 预测结果: %d 种商品", task_id, len(result_list))
    return ok(result_list)

# ── 修改接口 ─────────────────────────────────────────────────────────────────
@task_bp.route("/<int:task_id>/delete", methods=["DELETE"])
def delete_task(task_id: int):
    """删除预测任务，数据库 CASCADE 会自动清除关联的预测结果和合并文件记录。"""
    logger.info(f"收到删除请求: task_id={task_id}")

    task = PredictionTask.query.get(task_id)
    if not task:
        return not_found(f"预测任务 {task_id} 不存在")

    task_name = task.task_name
    task_type = task.prediction_type

    try:
        db.session.delete(task)
        db.session.commit()
        logger.info("✅ 成功删除预测任务: id=%d, name='%s', type=%s", task_id, task_name, task_type)
        return ok({"deleted": task_id, "task_name": task_name})
    except Exception as exc:
        db.session.rollback()
        logger.error("❌ 删除任务失败: id=%d, error=%s", task_id, str(exc))
        return fail(f"删除任务失败: {str(exc)}")

# 重命名接口（PUT /api/tasks/<id>/rename），请求体: {"task_name": "新名称"}
@task_bp.route("/<int:task_id>/rename", methods=["PUT"])
def rename_task(task_id: int):
    """重命名预测任务。请求体: {"task_name": "新名称"}"""
    data = request.get_json(silent=True) or {}
    new_name = data.get("task_name")

    if not new_name or not new_name.strip():
        return fail("任务名称不能为空")

    task = PredictionTask.query.get(task_id)
    if not task:
        return not_found(f"预测任务 {task_id} 不存在")

    old_name = task.task_name
    task.task_name = new_name.strip()

    try:
        db.session.commit()
        logger.info("✅ 重命名任务成功: id=%d, old='%s', new='%s'", task_id, old_name, task.task_name)
        return ok(task.to_dict())
    except Exception as exc:
        db.session.rollback()
        logger.error("❌ 重命名任务失败: id=%d, error=%s", task_id, str(exc))
        return fail(f"重命名失败: {str(exc)}")

# ── 批量删除和导出接口 ─────────────────────────────────────────────────────────
@task_bp.route("/batch-delete", methods=["DELETE"])
def batch_delete_tasks():
    """批量删除预测任务。请求体: {"task_ids": [1, 2, 3]}"""
    data = request.get_json(silent=True) or {}
    task_ids = data.get("task_ids", [])

    if not task_ids or not isinstance(task_ids, list):
        return fail("task_ids 必须是非空数组")

    tasks = PredictionTask.query.filter(PredictionTask.id.in_(task_ids)).all()

    found_ids = {task.id for task in tasks}
    missing_ids = set(task_ids) - found_ids
    if missing_ids:
        return not_found(f"以下任务不存在: {sorted(missing_ids)}")

    task_names = [task.task_name for task in tasks]

    try:
        for task in tasks:
            db.session.delete(task)
        db.session.commit()
        logger.info("✅ 批量删除任务成功: ids=%s, names=%s", task_ids, task_names)
        return ok({"deleted": task_ids, "count": len(task_ids), "task_names": task_names})
    except Exception as exc:
        db.session.rollback()
        logger.error("❌ 批量删除任务失败: ids=%s, error=%s", task_ids, str(exc))
        return fail(f"批量删除失败: {str(exc)}")

# 导出接口（GET /api/tasks/<id>/export），参数: ?format=csv|excel, ?grouped=true|false
@task_bp.get("/<int:task_id>/export")
def export_task_results(task_id: int):
    """
    导出预测结果为 CSV 或 Excel。

    参数: ?format=csv|excel（默认csv）, ?grouped=true|false（是否按商品分组）
    """
    export_format = request.args.get("format", "csv").lower()
    grouped = request.args.get("grouped", "false").lower() == "true"

    if export_format not in ("csv", "excel"):
        return fail("format参数必须是'csv'或'excel'")

    task = PredictionTask.query.get(task_id)
    if not task:
        return not_found(f"预测任务 {task_id} 不存在")

    results = (
        PredictionResult.query
        .filter_by(task_id=task_id)
        .order_by(PredictionResult.product_id, PredictionResult.date)
        .all()
    )

    if not results:
        return fail(f"任务 {task_id} 没有预测结果")

    try:
        if grouped:
            return export_grouped_results(results, task, export_format)
        else:
            return export_flattened_results(results, task, export_format)
    except Exception as exc:
        logger.error("❌ 导出任务结果失败: task_id=%d, error=%s", task_id, str(exc))
        return fail(f"导出失败: {str(exc)}")

# ── 导出实现 ─────────────────────────────────────────────────────────────────
def export_flattened_results(results, task, export_format):
    """扁平化导出：所有数据放一张表。"""
    def format_numeric(value):
        if value is None:
            return ""
        try:
            return str(max(0, int(math.ceil(float(value)))))
        except (TypeError, ValueError):
            return str(value) if value is not None else ""

    # 构建行数据
    data = []
    for r in results:
        row = {
            "商品名称": r.product_name,
            "日期": r.date.strftime("%Y-%m-%d") if r.date else "",
            "实际销量": format_numeric(r.actual_value),
            "预测销量": format_numeric(r.predicted_value),
            "置信下限": format_numeric(r.lower_bound),
            "置信上限": format_numeric(r.upper_bound),
            "数据类型": "历史数据" if r.result_type == "history" else "预测数据",
            "任务ID": task.id,
            "任务名称": task.task_name,
            "预测类型": "单次预测" if task.prediction_type == "single" else "合并预测",
            "预测天数": task.predict_days,
        }
        data.append(row)

    df = pd.DataFrame(data)

    if export_format == "csv":
        output = io.StringIO()
        df.to_csv(output, index=False, encoding="utf-8-sig")
        output.seek(0)
        filename = f"预测结果_任务{task.id}_{task.task_name}_扁平化.csv"
        return send_file(io.BytesIO(output.getvalue().encode("utf-8-sig")),
                         mimetype="text/csv", as_attachment=True, download_name=filename)
    else:
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="预测结果")
            worksheet = writer.sheets["预测结果"]
            worksheet.column_dimensions['B'].width = 15
            for cell in worksheet['B']:
                if cell.row > 1 and cell.value:
                    cell.number_format = 'yyyy-mm-dd'
            for col in ['C', 'D', 'E', 'F']:
                worksheet.column_dimensions[col].width = 12
            worksheet.column_dimensions['A'].width = 25
            worksheet.column_dimensions['G'].width = 10
            worksheet.column_dimensions['H'].width = 8
            worksheet.column_dimensions['I'].width = 25
            worksheet.column_dimensions['J'].width = 10
            worksheet.column_dimensions['K'].width = 8

        output.seek(0)
        filename = f"预测结果_任务{task.id}_{task.task_name}_扁平化.xlsx"
        return send_file(output,
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                         as_attachment=True, download_name=filename)

#   按商品分组导出：Excel 每个商品一个 sheet，CSV 每个商品用空行分隔。
def export_grouped_results(results, task, export_format):
    """按商品分组导出：Excel 每个商品一个 sheet，CSV 每个商品用空行分隔。"""
    def format_numeric(value):
        if value is None:
            return ""
        try:
            return str(max(0, int(math.ceil(float(value)))))
        except (TypeError, ValueError):
            return str(value) if value is not None else ""

    # 按商品分组
    grouped = {}
    for r in results:
        if r.product_name not in grouped:
            grouped[r.product_name] = []
        grouped[r.product_name].append(r)

    if export_format == "csv":
        output = io.StringIO()
        for i, (product_name, product_results) in enumerate(grouped.items()):
            if i > 0:
                output.write("\n\n")
            output.write(f"商品: {product_name}\n")
            product_data = []
            for r in product_results:
                row = {
                    "日期": r.date.strftime("%Y-%m-%d") if r.date else "",
                    "实际销量": format_numeric(r.actual_value),
                    "预测销量": format_numeric(r.predicted_value),
                    "置信下限": format_numeric(r.lower_bound),
                    "置信上限": format_numeric(r.upper_bound),
                    "数据类型": "历史数据" if r.result_type == "history" else "预测数据",
                }
                product_data.append(row)
            if product_data:
                df = pd.DataFrame(product_data)
                df.to_csv(output, index=False, encoding="utf-8-sig")

        output.seek(0)
        filename = f"预测结果_任务{task.id}_{task.task_name}_分组.csv"
        return send_file(io.BytesIO(output.getvalue().encode("utf-8-sig")),
                         mimetype="text/csv", as_attachment=True, download_name=filename)
    else:
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            for product_name, product_results in grouped.items():
                product_data = []
                for r in product_results:
                    row = {
                        "日期": r.date.strftime("%Y-%m-%d") if r.date else "",
                        "实际销量": format_numeric(r.actual_value),
                        "预测销量": format_numeric(r.predicted_value),
                        "置信下限": format_numeric(r.lower_bound),
                        "置信上限": format_numeric(r.upper_bound),
                        "数据类型": "历史数据" if r.result_type == "history" else "预测数据",
                    }
                    product_data.append(row)
                if product_data:
                    df = pd.DataFrame(product_data)
                    # sheet 名最长 31 字符，去掉特殊符号
                    sheet_name = product_name[:31].replace(":", "").replace("\\", "").replace("/", "").replace("?", "").replace("*", "").replace("[", "").replace("]", "")
                    if not sheet_name:
                        sheet_name = f"商品_{list(grouped.keys()).index(product_name) + 1}"

                    df.to_excel(writer, index=False, sheet_name=sheet_name)
                    worksheet = writer.sheets[sheet_name]
                    worksheet.column_dimensions['A'].width = 15
                    for cell in worksheet['A']:
                        if cell.row > 1 and cell.value:
                            cell.number_format = 'yyyy-mm-dd'
                    for col in ['B', 'C', 'D', 'E']:
                        worksheet.column_dimensions[col].width = 12
                    worksheet.column_dimensions['F'].width = 10

        output.seek(0)
        filename = f"预测结果_任务{task.id}_{task.task_name}_分组.xlsx"
        return send_file(output,
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                         as_attachment=True, download_name=filename)



# 创建单次预测接口（POST /api/tasks/predict），请求体: {"file_id": 1, "predict_days": 30}
@task_bp.post("/predict")
def create_single_predict():
    """
    创建单次预测：基于单个文件执行 ARIMA 预测（异步）。
    请求体: {"file_id": 1, "predict_days": 30, "product_ids": [1,2,3]}
    返回任务记录，前端通过轮询 GET /api/tasks/<id> 获取状态。
    """
    # 清理可能残留的坏 session 状态
    db.session.rollback()

    data = request.get_json(silent=True) or {}
    file_id     = data.get("file_id")
    predict_days = int(data.get("predict_days", 30))
    product_ids = data.get("product_ids")

    if not file_id:
        return fail("file_id 不能为空")
    if not (7 <= predict_days <= 90):
        return fail("predict_days 需在 7~90 之间")

    upload_file = UploadFile.query.get(file_id)
    if not upload_file:
        return not_found(f"文件 {file_id} 不存在")
    if upload_file.status != 1:
        return fail(f"文件「{upload_file.file_name}」解析失败，无法发起预测")

    # 写入任务记录（初始状态为"进行中"）
    task = PredictionTask(
        task_name=f"预测任务 #{_next_seq()}",
        file_id=file_id,
        prediction_type="single",
        predict_days=predict_days,
        selected_product_ids=json.dumps(product_ids) if product_ids else None,
        status=0,
        start_time=datetime.now(),
    )
    db.session.add(task)
    db.session.commit()
    logger.info("创建单次预测任务 task_id=%d，file_id=%d，predict_days=%d", task.id, file_id, predict_days)

    # 后台线程执行 ARIMA，立即返回任务给前端
    app = current_app._get_current_object()

    def _run():
        with app.app_context():
            try:
                run_arima_prediction(task.id)
            except Exception as exc:
                logger.exception("ARIMA 执行异常: task_id=%d, %s", task.id, exc)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()

    return ok(task.to_dict())

# 创建合并预测接口（POST /api/tasks/merge-predict），请求体: {"file_ids": [1, 2], "predict_days": 30}
@task_bp.post("/merge-predict")
def create_merge_predict():
    """
    创建合并预测：将多个文件的销售数据合并后执行 ARIMA（异步）。
    请求体: {"file_ids": [1, 2], "predict_days": 30, "product_ids": [1,2,3]}
    同一商品在不同文件中的数据会按日期叠加。
    返回任务记录，前端通过轮询 GET /api/tasks/<id> 获取状态。
    """
    # 清理可能残留的坏 session 状态
    db.session.rollback()

    data = request.get_json(silent=True) or {}
    file_ids     = data.get("file_ids", [])
    predict_days = int(data.get("predict_days", 30))
    product_ids = data.get("product_ids")

    if len(file_ids) < 2:
        return fail("至少选择 2 个文件进行合并预测")
    if not (7 <= predict_days <= 90):
        return fail("predict_days 需在 7~90 之间")

    for fid in file_ids:
        f = UploadFile.query.get(fid)
        if not f:
            return not_found(f"文件 {fid} 不存在")
        if f.status != 1:
            return fail(f"文件「{f.file_name}」解析失败，无法参与预测")

    # 写入任务和文件关联
    task = PredictionTask(
        task_name=f"合并预测任务 #{_next_seq()}",
        file_id=None,
        prediction_type="merge",
        predict_days=predict_days,
        selected_product_ids=json.dumps(product_ids) if product_ids else None,
        status=0,
        start_time=datetime.now(),
    )
    db.session.add(task)
    db.session.flush()  # 拿到 task.id

    for fid in file_ids:
        db.session.add(MergeTaskFile(task_id=task.id, file_id=fid))

    db.session.commit()
    logger.info("创建合并预测任务 task_id=%d，file_ids=%s，predict_days=%d", task.id, file_ids, predict_days)

    # 后台线程执行 ARIMA，立即返回任务给前端
    app = current_app._get_current_object()

    def _run():
        with app.app_context():
            try:
                run_arima_prediction(task.id)
            except Exception as exc:
                logger.exception("ARIMA 合并预测异常: task_id=%d, %s", task.id, exc)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()

    return ok(task.to_dict())


# ── 工具函数 ─────────────────────────────────────────────────────────────────

def _next_seq() -> int:
    """返回"当前总任务数+1"，用于自动编号。"""
    return (PredictionTask.query.count() or 0) + 1
