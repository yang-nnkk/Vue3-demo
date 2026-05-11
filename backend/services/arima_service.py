"""
ARIMA 销售预测核心服务：从数据库读取数据，多线程并行建模预测。

流程概览：
  1. 读取任务关联的销售数据
  2. 按商品分组，生成日粒度时间序列（缺失日期补 0）
  3. 多线程并行执行（每个商品独立线程）：
     a. ADF 检验判断是否需要差分
     b. auto_arima 自动搜索最优 (p,d,q) 参数
     c. statsmodels ARIMA 拟合，得到样本内拟合值
     d. 向前多步预测，输出均值 + 95% 置信区间
  4. 所有结果汇总后批量写入 prediction_results
  5. 更新任务状态（成功/失败）

每个商品独立建模，一个商品失败不影响其他。
线程池大小默认为 min(商品数, CPU核数*2)，可通过 MAX_ARIMA_WORKERS 环境变量调整。
"""
from __future__ import annotations
import json
import logging
import warnings
import time
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import math

import numpy as np
import pandas as pd

# 配置专用 logger
logger = logging.getLogger("arima")
logger.setLevel(logging.DEBUG)

# 如果没有配置过 handler，则添加一个 StreamHandler 输出到控制台，并设置格式化器。避免重复添加 handler 导致日志重复输出。
if not logger.handlers:
    _ch = logging.StreamHandler()
    _ch.setLevel(logging.DEBUG)
    _fmt = logging.Formatter(fmt="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
    _ch.setFormatter(_fmt)
    logger.addHandler(_ch)
    logger.propagate = False

# 屏蔽 statsmodels/pmdarima 的优化警告
warnings.filterwarnings("ignore")


# 主入口函数：执行 ARIMA 预测流程
def run_arima_prediction(task_id: int) -> bool:
    """
    执行完整的 ARIMA 预测流程。

    Returns:
        True  = 至少一个商品预测成功，任务标记为完成
        False = 全部失败或无数据，任务标记为失败
    """
    from extensions import db
    from models.prediction_task import PredictionTask
    from models.prediction_result import PredictionResult
    from models.merge_task_file import MergeTaskFile
    from models.sales_data import SalesData
    from models.product import Product

    task_start = time.time()
    _banner(f"ARIMA 预测任务启动  task_id={task_id}")

    # 查询任务
    task: PredictionTask = PredictionTask.query.get(task_id)
    if not task:
        logger.error("❌ 任务 %s 不存在，终止。", task_id)
        return False

    logger.info("📋 任务: %s | 类型: %s | 预测天数: %d",
                task.task_name, task.prediction_type, task.predict_days)

    # 解析用户选中的商品 ID 列表
    selected_ids: list[int] | None = None
    if task.selected_product_ids:
        try:
            selected_ids = json.loads(task.selected_product_ids)
        except (json.JSONDecodeError, TypeError):
            selected_ids = None

    # 确定哪些文件参与预测
    if task.prediction_type == "single":
        file_ids = [task.file_id]
    else:
        merges = MergeTaskFile.query.filter_by(task_id=task_id).all()
        file_ids = [m.file_id for m in merges]

    # 读取销售数据
    logger.info("\n[Step 1] 读取销售数据...")
    sales_query = SalesData.query.filter(SalesData.file_id.in_(file_ids))

    # 按用户选中的商品过滤
    if selected_ids:
        sales_query = sales_query.filter(SalesData.product_id.in_(selected_ids))
        logger.info("   按用户选择过滤: %d 种商品", len(selected_ids))

    sales = sales_query.all()
    if not sales:
        logger.error("❌ 未找到任何销售数据，终止任务。")
        _mark_failed(task, "无销售数据", db)
        return False

    df = pd.DataFrame([{
        "product_id":    s.product_id,
        "product_name":  s.product_name,
        "sale_date":     pd.to_datetime(s.sale_date),
        "sale_quantity": int(math.ceil(float(s.sale_quantity))),
    } for s in sales])

    product_names = df["product_name"].unique()
    logger.info("   共 %d 条记录，%d 种商品", len(df), len(product_names))

    # ── 预加载所有商品 DB 记录（避免线程中查库） ─────────────────────────────
    all_products = {p.product_name: p for p in Product.query.all()}

    # ── 准备每个商品的时间序列 ──────────────────────────────────────────────
    product_ts_list = []
    for product_name in product_names:
        pdata = df[df["product_name"] == product_name].copy()
        daily = (
            pdata.groupby("sale_date")["sale_quantity"]
            .sum()
            .reset_index()
            .sort_values("sale_date")
        )
        full_range = pd.date_range(daily["sale_date"].min(), daily["sale_date"].max(), freq="D")
        daily = daily.set_index("sale_date").reindex(full_range, fill_value=0.0)
        ts: np.ndarray = daily["sale_quantity"].values.astype(float)
        dates = daily.index.tolist()
        product_ts_list.append((product_name, ts, dates))

    # ── 多线程并行建模 ──────────────────────────────────────────────────────
    max_workers = min(
        int(os.environ.get("MAX_ARIMA_WORKERS", 0)) or len(product_ts_list),
        os.cpu_count() * 2 if os.cpu_count() else 4,
        len(product_ts_list),
    )
    max_workers = max(1, max_workers)
    logger.info("🚀 启动 %d 个线程并行建模 %d 种商品", max_workers, len(product_ts_list))

    def _model_one_product(args):
        """单个商品的 ARIMA 建模（在线程中执行）。"""
        pname, ts, dates = args
        t0 = time.time()
        result = {"product_name": pname, "success": False, "history": [], "forecast": [], "params": None}

        if pname not in all_products:
            logger.warning("⚠️  products 表中未找到 [%s]，跳过", pname)
            return result

        try:
            # ADF 检验 → 建议差分阶数 d
            d_init = _adf_suggest_d(ts)
            # auto_arima 搜索最优参数
            order = _select_order(ts, d_init)
            result["params"] = str(order)

            # 拟合模型
            from statsmodels.tsa.arima.model import ARIMA as StatsARIMA
            model = StatsARIMA(ts, order=order)
            fitted_model = model.fit()
            fitted_values = fitted_model.fittedvalues

            # 计算拟合误差
            valid_mask = ~np.isnan(fitted_values)
            if valid_mask.sum() > 0:
                residuals = ts[valid_mask] - fitted_values[valid_mask]
                mae  = np.mean(np.abs(residuals))
                rmse = np.sqrt(np.mean(residuals ** 2))
                mape = np.mean(np.abs(residuals / (ts[valid_mask] + 1e-8))) * 100
                logger.info("   📈 [%s] MAE=%.4f  RMSE=%.4f  MAPE=%.2f%%  AIC=%.4f",
                            pname, mae, rmse, mape, fitted_model.aic)

            # 向前预测 + 95% 置信区间
            forecast_res = fitted_model.get_forecast(steps=task.predict_days)
            forecast_mean = forecast_res.predicted_mean
            conf_int_raw = forecast_res.conf_int(alpha=0.05)
            if hasattr(conf_int_raw, "iloc"):
                conf_lower = conf_int_raw.iloc[:, 0].values
                conf_upper = conf_int_raw.iloc[:, 1].values
            else:
                conf_lower = conf_int_raw[:, 0]
                conf_upper = conf_int_raw[:, 1]

            product = all_products[pname]

            # 构建历史拟合结果
            for i, dt in enumerate(dates):
                fv = float(fitted_values[i]) if i < len(fitted_values) else None
                result["history"].append(PredictionResult(
                    task_id=task_id, product_id=product.id, product_name=pname,
                    date=dt.date(),
                    actual_value=int(math.ceil(float(ts[i]))) if ts[i] is not None else None,
                    predicted_value=int(math.ceil(fv)) if fv is not None else None,
                    lower_bound=None, upper_bound=None, result_type="history",
                ))

            # 构建未来预测结果
            last_date = dates[-1]
            for i in range(task.predict_days):
                fc_date = last_date + pd.Timedelta(days=i + 1)
                lower = float(conf_lower[i]) if i < len(conf_lower) else None
                upper = float(conf_upper[i]) if i < len(conf_upper) else None
                result["forecast"].append(PredictionResult(
                    task_id=task_id, product_id=product.id, product_name=pname,
                    date=fc_date.date(), actual_value=None,
                    predicted_value=int(math.ceil(float(forecast_mean[i]))) if forecast_mean[i] is not None else None,
                    lower_bound=max(0, int(math.ceil(lower))) if lower is not None else None,
                    upper_bound=max(0, int(math.ceil(upper))) if upper is not None else None,
                    result_type="forecast",
                ))

            result["success"] = True
            logger.info("   ✅ [%s] ARIMA%s 完成，耗时 %.2f 秒", pname, order, time.time() - t0)

        except Exception as exc:
            logger.exception("❌ 商品 [%s] 建模失败: %s", pname, exc)

        return result

    # 提交所有商品到线程池
    arima_params: dict[str, str] = {}
    success_count = 0
    all_results = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(_model_one_product, args): args[0] for args in product_ts_list}
        for future in as_completed(futures):
            all_results.append(future.result())

    # ── 批量写入数据库 ──────────────────────────────────────────────────────
    for r in all_results:
        if r["success"]:
            success_count += 1
            if r["params"]:
                arima_params[r["product_name"]] = r["params"]
            if r["history"]:
                db.session.bulk_save_objects(r["history"])
                logger.info("   💾 [%s] 历史拟合: %d 条", r["product_name"], len(r["history"]))
            if r["forecast"]:
                db.session.bulk_save_objects(r["forecast"])
                logger.info("   💾 [%s] 未来预测: %d 条", r["product_name"], len(r["forecast"]))

    # 更新任务状态
    _banner("预测任务结束")
    if success_count == 0:
        logger.error("❌ 所有商品建模均失败")
        _mark_failed(task, "所有商品建模均失败", db)
        return False

    task.status = 1
    task.product_count = success_count
    task.arima_params = json.dumps(arima_params, ensure_ascii=False)
    task.end_time = datetime.now()
    db.session.commit()

    logger.info("✅ 任务完成: %d / %d 商品成功，总耗时 %.2f 秒",
                success_count, len(product_names), time.time() - task_start)
    return True


# ADF 检验
def _adf_suggest_d(ts: np.ndarray) -> int:
    """
    ADF 平稳性检验：p≤0.05 → 平稳(d=0)，否则非平稳(d=1)。
    """
    if len(ts) < 5:
        return 1

    try:
        from statsmodels.tsa.stattools import adfuller
        result = adfuller(ts, autolag="AIC")
        p_value = result[1]
        logger.info("   ADF p-value=%.4f → %s", p_value, "平稳(d=0)" if p_value <= 0.05 else "非平稳(d=1)")
        return 0 if p_value <= 0.05 else 1
    except Exception as exc:
        logger.warning("   ADF 检验失败 (%s)，默认 d=1", exc)
        return 1

# auto_arima 搜索最优 (p,d,q) 参数
def _select_order(ts: np.ndarray, d_init: int = 1) -> tuple[int, int, int]:
    """
    用 pmdarima.auto_arima 搜索最优 ARIMA(p,d,q)，以 AIC 最小为标准。
    序列太短或搜索失败时回退到 (1, d_init, 1)。
    """
    if len(ts) < 10:
        return (1, d_init, 1)

    try:
        import pmdarima as pm
        model = pm.auto_arima(
            ts, start_p=0, max_p=3, start_q=0, max_q=3,
            d=None, max_d=2, seasonal=False, stepwise=True,
            error_action="ignore", suppress_warnings=True,
            information_criterion="aic",
        )
        logger.info("   auto_arima 结果: AIC=%.4f  BIC=%.4f", model.aic(), model.bic())
        return model.order
    except Exception as exc:
        fallback = (1, d_init, 1)
        logger.warning("   auto_arima 失败 (%s)，回退到 %s", exc, fallback)
        return fallback

# 其他辅助函数
def _mark_failed(task, msg: str, db) -> None:
    """将任务标记为失败状态。"""
    task.status = 2
    task.error_msg = msg[:500]
    task.end_time = datetime.now()
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()

# 在控制台打印分隔线，方便看日志
def _banner(title: str, char: str = "=", width: int = 60) -> None:
    """在控制台打印分隔线，方便看日志。"""
    logger.info("")
    logger.info(char * width)
    logger.info("  %s", title)
    logger.info(char * width)
