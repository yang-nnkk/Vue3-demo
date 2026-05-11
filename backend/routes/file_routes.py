"""
文件管理接口：上传、查询、删除 Excel/CSV 文件。
GET    /api/files         → 文件列表（按时间倒序）
POST   /api/files/upload  → 上传并解析文件
DELETE /api/files/<id>    → 删除文件
"""
from __future__ import annotations
import os
import logging

from flask import Blueprint, request, current_app

from sqlalchemy import func

from extensions import db
from models.upload_file import UploadFile
from models.product import Product
from models.sales_data import SalesData
from services.file_service import parse_and_save
from utils.response import ok, fail, not_found

logger = logging.getLogger("file_routes")

file_bp = Blueprint("file", __name__, url_prefix="/api/files")

# 文件列表接口（GET /api/files?limit=10）
@file_bp.get("")
def list_files():
    """返回所有已上传文件，可选 limit 限制条数。"""
    limit = request.args.get("limit", type=int)
    query = UploadFile.query.order_by(UploadFile.upload_time.desc())
    if limit:
        query = query.limit(limit)
    files = query.all()
    logger.info("查询文件列表: limit=%s，返回 %d 条", limit or "全部", len(files))
    return ok([f.to_dict() for f in files])

# 文件上传接口（POST /api/files/upload），表单字段: file（必填）和 remark（可选）
@file_bp.post("/upload")
def upload_file():
    """
    接收文件上传（multipart/form-data），解析并写入数据库。

    表单字段：file（必填）和 remark（可选备注）。
    支持格式：.xlsx / .xls / .csv。
    """
    if "file" not in request.files:
        return fail("请选择要上传的文件")

    file_obj = request.files["file"]
    original_name: str = file_obj.filename or ""
    if not original_name:
        return fail("文件名为空")

    # 检查扩展名是否在白名单内
    ext = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else ""
    allowed = current_app.config.get("ALLOWED_EXTENSIONS", {"xlsx", "xls", "csv"})
    if ext not in allowed:
        return fail(f"不支持的文件类型 .{ext}，请上传 xlsx / xls / csv 格式文件")

    remark = request.form.get("remark", "")
    logger.info("收到文件上传请求: %s（%.1f KB）",
                original_name, len(file_obj.read()) / 1024)
    file_obj.seek(0)  # 读完后重置文件指针

    try:
        upload_file_obj = parse_and_save(file_obj, original_name, remark)
        logger.info("文件上传成功: id=%d，记录数=%d，商品数=%d",
                    upload_file_obj.id, upload_file_obj.record_count, upload_file_obj.product_count)
        return ok(upload_file_obj.to_dict())
    except ValueError as exc:
        logger.warning("文件解析失败: %s", exc)
        return fail(str(exc))
    except Exception as exc:
        current_app.logger.exception("文件上传内部错误: %s", exc)
        return fail("服务器内部错误，请检查文件格式后重试")

# 批量删除接口（DELETE /api/files/batch-delete），请求体: {"file_ids": [1, 2, 3]}
@file_bp.route("/batch-delete", methods=["DELETE"])
def batch_delete_files():
    """批量删除文件。请求体: {"file_ids": [1, 2, 3]}"""
    data = request.get_json(silent=True) or {}
    file_ids = data.get("file_ids", [])

    if not file_ids or not isinstance(file_ids, list):
        return fail("file_ids 必须是非空数组")

    upload_files = UploadFile.query.filter(UploadFile.id.in_(file_ids)).all()

    found_ids = {f.id for f in upload_files}
    missing_ids = set(file_ids) - found_ids
    if missing_ids:
        return not_found(f"以下文件不存在: {sorted(missing_ids)}")

    file_names = [f.file_name for f in upload_files]

    # 删除磁盘文件
    for f in upload_files:
        if f.file_path and os.path.exists(f.file_path):
            try:
                os.remove(f.file_path)
                logger.info("磁盘文件已删除: %s", f.file_path)
            except OSError as exc:
                logger.warning("磁盘文件删除失败（已忽略）: %s", exc)

    try:
        for f in upload_files:
            db.session.delete(f)
        db.session.commit()
        logger.info("批量删除文件成功: ids=%s, names=%s", file_ids, file_names)

        # 清理不再被任何销售数据引用的孤立商品
        _cleanup_orphan_products()

        return ok({"deleted": file_ids, "count": len(file_ids), "file_names": file_names})
    except Exception as exc:
        db.session.rollback()
        logger.error("批量删除文件失败: ids=%s, error=%s", file_ids, str(exc))
        return fail(f"批量删除失败: {str(exc)}")

# 单个删除接口（DELETE /api/files/<id>）
@file_bp.delete("/<int:file_id>")
def delete_file(file_id: int):
    """删除指定文件：同时删除磁盘文件和数据库记录。"""
    upload_file_obj = UploadFile.query.get(file_id)
    if not upload_file_obj:
        return not_found(f"文件 {file_id} 不存在")

    file_name = upload_file_obj.file_name

    # 尝试删除磁盘文件（文件可能已被手动删除，忽略错误）
    if upload_file_obj.file_path and os.path.exists(upload_file_obj.file_path):
        try:
            os.remove(upload_file_obj.file_path)
            logger.info("磁盘文件已删除: %s", upload_file_obj.file_path)
        except OSError as exc:
            logger.warning("磁盘文件删除失败（已忽略）: %s", exc)

    db.session.delete(upload_file_obj)
    db.session.commit()

    # 清理不再被任何销售数据引用的孤立商品
    _cleanup_orphan_products()

    logger.info("文件记录已删除: id=%d name=%s", file_id, file_name)
    return ok({"success": True})


def _cleanup_orphan_products():
    """删除不再被 sales_data 引用的商品记录。"""
    try:
        # 找出所有还有销售数据的商品 ID
        referenced_ids = db.session.query(SalesData.product_id).distinct().subquery()
        # 删除不在其中的商品
        deleted = Product.query.filter(
            ~Product.id.in_(referenced_ids)
        ).delete(synchronize_session=False)
        if deleted:
            db.session.commit()
            logger.info("清理孤立商品: %d 条", deleted)
    except Exception as exc:
        db.session.rollback()
        logger.warning("清理孤立商品失败（已忽略）: %s", exc)
