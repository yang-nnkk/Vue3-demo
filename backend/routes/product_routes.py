"""
商品管理接口：查询商品列表、批量更新分类。
GET  /api/products           → 商品列表
GET  /api/products/by-file/<file_id> → 获取某文件涉及的商品
PUT  /api/products/category  → 批量更新商品分类
"""
from flask import Blueprint, request

from extensions import db
from models.product import Product
from models.sales_data import SalesData
from utils.response import ok, fail

product_bp = Blueprint("product", __name__, url_prefix="/api/products")


@product_bp.get("")
def list_products():
    """返回所有商品，可按分类过滤。"""
    category = request.args.get("category")
    query = Product.query.order_by(Product.create_time.desc())
    if category:
        query = query.filter_by(category=category)
    products = query.all()
    return ok([p.to_dict() for p in products])


@product_bp.get("/by-file/<int:file_id>")
def list_products_by_file(file_id: int):
    """返回指定文件中涉及的所有商品（去重）。"""
    product_ids = (
        db.session.query(SalesData.product_id)
        .filter(SalesData.file_id == file_id)
        .distinct()
        .all()
    )
    ids = [row[0] for row in product_ids]
    if not ids:
        return ok([])
    products = Product.query.filter(Product.id.in_(ids)).all()
    return ok([p.to_dict() for p in products])


@product_bp.put("/category")
def batch_update_category():
    """批量更新商品分类。请求体: {"product_ids": [1,2,3], "category": "饮料"}"""
    data = request.get_json(silent=True) or {}
    product_ids = data.get("product_ids", [])
    category = data.get("category", "").strip()

    if not product_ids or not isinstance(product_ids, list):
        return fail("product_ids 必须是非空数组")
    if not category:
        return fail("category 不能为空")

    updated = Product.query.filter(Product.id.in_(product_ids)).update(
        {"category": category}, synchronize_session=False
    )
    db.session.commit()
    return ok({"updated": updated})
