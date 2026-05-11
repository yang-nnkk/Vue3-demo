"""
文件解析服务：将上传的 Excel/CSV 解析为销售数据并写入数据库。

列名匹配：支持中英文列名模糊匹配（如"销售数量"、"sale_quantity"等）。
必填列：商品名称、日期、销售数量。
选填列：销售金额（无则默认 0）。

解析失败时会写入一条 status=0 的失败记录。
"""
from __future__ import annotations
import os
import uuid
import logging
import math

import pandas as pd
from flask import current_app

from extensions import db
from models.upload_file import UploadFile
from models.product import Product
from models.sales_data import SalesData

logger = logging.getLogger("file_service")

# 列名别名：key 是标准字段，value 是能识别的所有中英文列名
COLUMN_ALIASES: dict[str, list[str]] = {
    "product_name":  ["商品名称", "品名", "商品", "product_name", "商品名", "产品名称", "产品名"],
    "sale_date":     ["日期", "销售日期", "sale_date", "date", "时间", "销售时间"],
    "sale_quantity": ["销售数量", "数量", "sale_quantity", "quantity", "销量", "销售量"],
    "sale_amount":   ["销售金额", "金额", "sale_amount", "amount", "销售额", "销售总额"],
    "category":      ["分类", "品类", "商品分类", "product_category", "category", "商品类别", "类别"],
}


# 匹配列
def _detect_col(df_cols: list[str], aliases: list[str]) -> str | None:
    """
    在 DataFrame 列名中查找与别名匹配的第一个列名。

    匹配策略（按优先级）：
      1. 精确匹配：列名去空格后 == 别名（最优先）
      2. 前缀匹配：列名以别名开头（如 '销售数量（件）' 以 '销售数量' 开头）
      3. 后缀匹配：列名以别名结尾（如 '本月日期' 以 '日期' 结尾）
      4. 包含匹配：兜底，列名中包含别名

    Args:
        df_cols: DataFrame 的列名列表
        aliases: 候选别名列表

    Returns:
        匹配到的原始列名，未匹配返回 None
    """
    stripped_map = {c.strip(): c for c in df_cols}  # {净列名 → 原始列名}

    # ── Pass 1: 精确匹配 ──────────────────────────────────────────────────
    for alias in aliases:
        if alias in stripped_map:
            return stripped_map[alias]

    # ── Pass 2: 前缀匹配（列名以别名开头） ────────────────────────────────
    for alias in aliases:
        for clean_col, orig_col in stripped_map.items():
            if clean_col.startswith(alias):
                return orig_col

    # ── Pass 3: 后缀匹配（列名以别名结尾） ────────────────────────────────
    for alias in aliases:
        for clean_col, orig_col in stripped_map.items():
            if clean_col.endswith(alias):
                return orig_col

    # ── Pass 4: 包含匹配（兜底） ──────────────────────────────────────────
    for alias in aliases:
        for clean_col, orig_col in stripped_map.items():
            if alias in clean_col:
                return orig_col

    return None


# 保存真实文件到upload
def _save_file(file_obj, original_name: str) -> str:
    """
    将 Flask 上传文件对象保存到本地 uploads/ 目录。
    使用 UUID 前缀避免文件名冲突。

    Args:
        file_obj: Flask request.files 中的 FileStorage 对象
        original_name: 原始文件名（用于保留扩展名）

    Returns:
        文件保存后的绝对路径
    """
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}_{original_name}"
    save_path = os.path.join(upload_dir, unique_name)
    file_obj.save(save_path)
    return save_path


# 解析文件、存储到数据库
def parse_and_save(file_obj, original_name: str, remark: str = "") -> UploadFile:
    """
    解析上传文件并将销售数据写入数据库。

    流程：
      1. 保存文件到 uploads/ 目录
      2. 用 pandas 读取为 DataFrame
      3. 智能识别列名（通过别名映射）
      4. 数据清洗（日期解析、数值转换、去无效行）
      5. 写入 upload_files 记录
      6. 注册新商品到 products 表（已存在则跳过）
      7. 批量写入 sales_data 记录

    Args:
        file_obj: Flask FileStorage 上传文件对象
        original_name: 原始文件名（含扩展名）
        remark: 备注信息（可选）

    Returns:
        新创建的 UploadFile 模型对象

    Raises:
        ValueError: 文件读取失败、列名缺失或数据为空时抛出
    """
    logger.info("开始解析文件: %s", original_name)

    # ── 保存文件 ────────────────────────────────────────────────────────────
    save_path = _save_file(file_obj, original_name)
    file_size = os.path.getsize(save_path)
    ext = original_name.rsplit(".", 1)[-1].lower()
    logger.info("文件已保存: %s（%.1f KB）", save_path, file_size / 1024)

    # ── 读取文件为 DataFrame ────────────────────────────────────────────────
    try:
        if ext == "csv":
            # utf-8-sig 可正确处理带 BOM 的 CSV
            df = pd.read_csv(save_path, encoding="utf-8-sig")
        else:
            # openpyxl 引擎支持 .xlsx；xlrd 支持 .xls（旧格式）
            # 自动检测正确的标题行（支持前几行是装饰性标题的情况）
            df = _read_excel_auto_header(save_path, ext)
    except Exception as exc:
        _record_failed(original_name, save_path, ext, file_size, str(exc), remark)
        raise ValueError(f"文件读取失败: {exc}") from exc

    logger.info("文件读取成功，原始行数: %d，列: %s", len(df), df.columns.tolist())

    # ── 标准化列名（去首尾空格） ────────────────────────────────────────────
    df.columns = [str(c).strip() for c in df.columns]

    # ── 列名识别 ────────────────────────────────────────────────────────────
    col_map: dict[str, str] = {}
    for field, aliases in COLUMN_ALIASES.items():
        found = _detect_col(df.columns.tolist(), aliases)
        if found:
            col_map[field] = found
            logger.info("  列识别: [%s] → 标准字段 [%s]", found, field)

    # 检查必填列是否都找到
    required = ["product_name", "sale_date", "sale_quantity"]
    missing = [f for f in required if f not in col_map]
    if missing:
        msg = f"缺少必要列: {missing}；当前列名: {df.columns.tolist()}"
        _record_failed(original_name, save_path, ext, file_size, msg, remark)
        raise ValueError(msg)

    # ── 只保留需要的列并重命名 ──────────────────────────────────────────────
    df = df[list(col_map.values())].rename(columns={v: k for k, v in col_map.items()})

    # ── 数据清洗 ────────────────────────────────────────────────────────────
    # 日期解析（兼容多种日期格式）
    df["sale_date"] = pd.to_datetime(df["sale_date"], errors="coerce").dt.date
    # 数量/金额转为数值
    df["sale_quantity"] = pd.to_numeric(df["sale_quantity"], errors="coerce").fillna(0.0)
    if "sale_amount" in df.columns:
        df["sale_amount"] = pd.to_numeric(df["sale_amount"], errors="coerce").fillna(0.0)
    else:
        df["sale_amount"] = 0.0

    # 丢弃无效行
    before = len(df)
    df = df.dropna(subset=["product_name", "sale_date"])
    df = df[df["sale_quantity"] >= 0]
    after = len(df)
    if before != after:
        logger.warning("清洗后丢弃 %d 行无效数据", before - after)

    if df.empty:
        msg = "文件中无有效数据行"
        _record_failed(original_name, save_path, ext, file_size, msg, remark)
        raise ValueError(msg)

    logger.info("数据清洗完成: 有效行数=%d，商品种数=%d",
                len(df), df["product_name"].nunique())

    # ── 写入 upload_files 记录 ──────────────────────────────────────────────
    upload_file = UploadFile(
        file_name=original_name,
        file_path=save_path,
        file_type=ext,
        file_size=file_size,
        record_count=len(df),
        product_count=df["product_name"].nunique(),
        status=1,
        remark=remark,
    )
    db.session.add(upload_file)
    db.session.flush()  # 获取自增 id，用于后续关联

    # ── 注册商品（不存在则新建，已存在则复用） ──────────────────────────────
    # 构建 商品名→分类 的映射（文件有分类列时从文件读取，否则默认"通用"）
    has_category_col = "category" in df.columns
    name_cat_map: dict[str, str] = {}
    if has_category_col:
        for _, row in df[["product_name", "category"]].drop_duplicates(subset=["product_name"]).iterrows():
            name_cat_map[str(row["product_name"]).strip()] = str(row["category"]).strip() or "通用"
        logger.info("  检测到分类列，共 %d 种分类: %s",
                    len(set(name_cat_map.values())), list(set(name_cat_map.values())))
    else:
        logger.info("  未检测到分类列，所有商品默认分类为\"通用\"")

    product_id_map: dict[str, int] = {}
    for name in df["product_name"].unique():
        name = str(name).strip()
        product = Product.query.filter_by(product_name=name).first()
        if not product:
            category = name_cat_map.get(name, "通用") if has_category_col else "通用"
            product = Product(
                product_name=name,
                category=category,
                first_appear_file_id=upload_file.id,
            )
            db.session.add(product)
            db.session.flush()
            logger.info("  新增商品: %s (id=%d, 分类=%s)", name, product.id, category)
        elif has_category_col and name in name_cat_map:
            # 商品已存在但本次文件有分类列 → 更新分类
            new_cat = name_cat_map[name]
            if product.category != new_cat:
                logger.info("  更新商品分类: %s (%s → %s)", name, product.category, new_cat)
                product.category = new_cat
        product_id_map[name] = product.id

    # ── 批量插入销售数据 ────────────────────────────────────────────────────
    records = []
    for _, row in df.iterrows():
        name = str(row["product_name"]).strip()
        records.append(SalesData(
            file_id=upload_file.id,
            product_id=product_id_map.get(name, 0),
            product_name=name,
            sale_date=row["sale_date"],
            sale_quantity=int(math.ceil(float(row["sale_quantity"]))),
            sale_amount=float(row.get("sale_amount", 0) or 0),
        ))

    db.session.bulk_save_objects(records)
    db.session.commit()
    logger.info("文件解析完成，写入销售记录 %d 条", len(records))
    return upload_file


# 读取excel文件
def _read_excel_auto_header(save_path: str, ext: str):
    """
    智能读取 Excel 文件，自动检测真正的列标题行。
    策略：逐行尝试 header=0,1,2,3,4，
    检查该行是否包含至少一个已知列名别名，找到则返回对应 DataFrame。
    适用于文件前几行是装饰性标题/说明/logo 的情况。
    """
    import itertools
    all_aliases = list(itertools.chain.from_iterable(COLUMN_ALIASES.values()))

    engine = "openpyxl" if ext == "xlsx" else None

    for header_row in range(5):   # 尝试第 0~4 行作为标题行
        try:
            df_try = pd.read_excel(save_path, engine=engine, header=header_row)
            cols = [str(c).strip() for c in df_try.columns]
            # 如果这一行包含任意一个已知别名，认为这就是标题行
            if any(alias in cols for alias in all_aliases):
                logger.info("检测到标题行在第 %d 行（0-indexed）", header_row)
                df_try.columns = cols
                return df_try
        except Exception:
            continue

    # 所有尝试均失败，用默认方式读取（header=0）
    return pd.read_excel(save_path, engine=engine, header=0)

# 写入失败回显
def _record_failed(file_name, file_path, file_type, file_size, error_msg, remark):
    """
    写入一条解析失败的上传记录（status=0），
    确保前端能在文件列表中看到失败状态及原因。
    """
    try:
        f = UploadFile(
            file_name=file_name,
            file_path=file_path,
            file_type=file_type,
            file_size=file_size,
            status=0,
            error_msg=error_msg[:500],
            remark=remark,
        )
        db.session.add(f)
        db.session.commit()
        logger.error("文件解析失败已记录: %s — %s", file_name, error_msg)
    except Exception:
        db.session.rollback()
